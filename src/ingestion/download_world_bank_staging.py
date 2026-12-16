"""Download gap-driven WDI indicators into an isolated staging database.

No changes are made to the production DuckDB file. This script uses the
official World Bank Indicators API v2, preserves provider metadata and keeps
missing values null. Run from the repository root.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
PRODUCTION_DB = ROOT / "databases/relational/economic_history.duckdb"
STAGING_DB = ROOT / "databases/relational/economic_history_staging.duckdb"
STAGING = ROOT / "data/processed/staging/world_bank_api"
RAW = ROOT / "data/raw/staging/world_bank_api"
API = "https://api.worldbank.org/v2"
START_YEAR, END_YEAR = 1900, 2026
PER_PAGE = 20000
PAUSE_SECONDS = 0.25

# Codes are absent from the current `world_bank` table. Existing indicators
# are deliberately not re-downloaded.
INDICATORS = {
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "NY.GDP.MKTP.PP.CD": "GDP, PPP (current international $)",
    "NY.GDP.PCAP.PP.CD": "GDP per capita, PPP (current international $)",
    "NY.GDP.PCAP.PP.KD": "GDP per capita, PPP (constant international $)",
    "FR.INR.RINR": "Real interest rate (%)",
    "PA.NUS.FCRF": "Official exchange rate (LCU per US$, period average)",
    "FI.RES.TOTL.CD": "Total reserves including gold (current US$)",
    "DT.DOD.DECT.CD": "External debt stocks, total (current US$)",
    "GC.BAL.CASH.GD.ZS": "Cash surplus/deficit (% of GDP)",
    "MS.MIL.XPND.GD.ZS": "Military expenditure (% of GDP)",
    "BX.KLT.DINV.WD.GD.ZS": "Foreign direct investment, net inflows (% of GDP)",
    "SI.POV.GINI": "Gini index",
    "SI.POV.NAHC": "Poverty headcount ratio at national poverty lines (%)",
    "SL.AGR.EMPL.ZS": "Employment in agriculture (% of total employment)",
    "SL.IND.EMPL.ZS": "Employment in industry (% of total employment)",
    "SL.SRV.EMPL.ZS": "Employment in services (% of total employment)",
}

COLUMNS = [
    "country_code", "country", "region", "entity_type", "year", "indicator_code",
    "indicator", "value", "unit", "obs_status", "data_status", "source",
    "source_url", "source_organization", "source_note", "source_period",
    "last_updated", "retrieved_at_utc", "provider_decimal",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "EconomicHistoryAI/1.0 (research corpus; World Bank WDI staging)",
        "Accept": "application/json",
    })
    session.mount("https://", HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=1.5, status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",), respect_retry_after_header=True,
    )))
    return session


def get_json(session: requests.Session, url: str, params: dict | None = None):
    response = session.get(url, params=params, timeout=90)
    response.raise_for_status()
    try:
        data = response.json()
    except requests.JSONDecodeError as exc:
        raise ValueError(f"API returned non-JSON at {response.url}") from exc
    if isinstance(data, dict) and data.get("message"):
        raise ValueError(f"API error at {response.url}: {data['message']}")
    return response.url, data


def paginated(session: requests.Session, url: str, params: dict):
    page_number = 1
    while True:
        params = {**params, "page": page_number}
        request_url, data = get_json(session, url, params)
        if not isinstance(data, list) or len(data) < 2 or not isinstance(data[1], list):
            raise ValueError(f"Unexpected API structure for {request_url}; response={repr(data)[:1000]}")
        paging, records = data
        yield request_url, paging, records
        if page_number >= int(paging.get("pages", 1)):
            break
        page_number += 1
        time.sleep(PAUSE_SECONDS)


def metadata_for(session, code: str):
    url = f"{API}/indicator/{code}"
    request_url, data = get_json(session, url, {"format": "json", "per_page": 100})
    if not isinstance(data, list) or len(data) < 2 or not data[1]:
        raise LookupError(f"Indicator metadata not found: {code}")
    found = next((item for item in data[1] if item.get("id") == code), None)
    if not found:
        raise LookupError(f"Indicator metadata ID did not match: {code}")
    return request_url, found


def fetch_indicator(session, code: str, expected_label: str, retrieved: str):
    raw_path = RAW / f"{code.replace('.', '_')}.json"
    compressed_path = RAW / f"{code.replace('.', '_')}.json.gz"
    for cached_path in (raw_path, compressed_path):
        if cached_path.exists():
            opener = gzip.open if cached_path.suffix == ".gz" else open
            with opener(cached_path, "rt", encoding="utf-8") as file:
                cached = json.load(file)
            meta = cached.get("indicator_metadata", {})
            rows = cached.get("observations", [])
            if meta.get("id") != code or any(row.get("indicator_code") != code for row in rows):
                raise ValueError(f"Cached raw file does not match indicator {code}: {cached_path}")
            return meta, cached.get("pages", []), rows, cached_path

    meta_url, meta = metadata_for(session, code)
    endpoint = f"{API}/country/all/indicator/{code}"
    params = {
        "format": "json", "date": f"{START_YEAR}:{END_YEAR}",
        "per_page": PER_PAGE,
    }
    rows = []
    page_meta = []
    for request_url, paging, records in paginated(session, endpoint, params):
        page_meta.append({"url": request_url, "page": paging.get("page"),
                          "pages": paging.get("pages"), "total": paging.get("total"),
                          "lastupdated": paging.get("lastupdated")})
        for item in records:
            country = item.get("country") or {}
            region = country.get("region") or {}
            value = item.get("value")
            try:
                value = None if value is None else float(value)
            except (TypeError, ValueError):
                raise ValueError(f"Non-numeric WDI observation: {code} {item.get('date')} {value!r}")
            iso3 = item.get("countryiso3code") or country.get("id")
            rows.append({
                "country_code": iso3, "country": country.get("value"),
                "region": region.get("value"),
                "entity_type": "aggregate" if region.get("id") == "NA" else "country_or_area",
                "year": int(item["date"]), "indicator_code": code,
                "indicator": (item.get("indicator") or {}).get("value") or meta.get("name") or expected_label,
                "value": value, "unit": item.get("unit"),
                "obs_status": item.get("obs_status"),
                "data_status": "not_provided_by_api" if not item.get("obs_status") else str(item["obs_status"]),
                "source": "World Bank", "source_url": request_url,
                "source_organization": meta.get("sourceOrganization"),
                "source_note": meta.get("sourceNote"),
                "source_period": meta.get("source"),
                # Filled from the API pagination envelope below, where WDI
                # exposes its dataset refresh timestamp (not indicator prose).
                "last_updated": None,
                "retrieved_at_utc": retrieved,
                "provider_decimal": item.get("decimal"),
            })
    api_last_updated = next(
        (page.get("lastupdated") for page in page_meta if page.get("lastupdated")),
        None,
    )
    for row in rows:
        row["last_updated"] = api_last_updated
    if rows and any(row["indicator_code"] != code for row in rows):
        raise ValueError(f"API returned an unexpected indicator for {code}")
    raw_path = compressed_path
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({
        "indicator_metadata_url": meta_url, "indicator_metadata": meta,
        "pages": page_meta, "observations": rows,
    }, ensure_ascii=False, separators=(",", ":")) + "\n"
    with gzip.open(raw_path, "wt", encoding="utf-8", compresslevel=6) as file:
        file.write(payload)
    return meta, page_meta, rows, raw_path


def main() -> int:
    if STAGING_DB.exists():
        raise FileExistsError(f"Refusing to overwrite existing staging DB: {STAGING_DB}")
    STAGING.mkdir(parents=True, exist_ok=True)
    before_hash = sha256(PRODUCTION_DB)
    retrieved = datetime.now(timezone.utc).isoformat()
    session = make_session()
    all_rows, indicator_results, errors = [], [], []
    for code, label in INDICATORS.items():
        try:
            meta, pages, rows, raw_path = fetch_indicator(session, code, label, retrieved)
            all_rows.extend(rows)
            indicator_results.append({
                "indicator_code": code, "requested_label": label,
                "api_name": meta.get("name"), "source_note": meta.get("sourceNote"),
                "source_organization": meta.get("sourceOrganization"),
                "last_updated": next((p.get("lastupdated") for p in pages if p.get("lastupdated")), None),
                "observations": len(rows),
                "non_null_values": sum(r["value"] is not None for r in rows),
                "countries_or_areas": len({r["country_code"] for r in rows if r["country_code"]}),
                "year_min": min((r["year"] for r in rows), default=None),
                "year_max": max((r["year"] for r in rows), default=None),
                "pages": pages, "metadata_url": f"{API}/indicator/{code}?format=json",
                "raw_file": raw_path.relative_to(ROOT).as_posix(),
                "raw_sha256": sha256(raw_path),
                "status": "downloaded" if rows else "no_observations",
            })
            print(f"{code}: {len(rows)} rows; {sum(r['value'] is not None for r in rows)} values", flush=True)
        except (requests.RequestException, ValueError, LookupError) as exc:
            errors.append({"indicator_code": code, "error": f"{type(exc).__name__}: {exc}"})
            print(f"ERROR {code}: {type(exc).__name__}: {exc}", flush=True)
        time.sleep(PAUSE_SECONDS)

    if not all_rows:
        raise RuntimeError("No WDI observations were retrieved")
    csv_path = STAGING / "world_bank_expansion.csv"
    tmp_csv = csv_path.with_suffix(".csv.tmp")
    with tmp_csv.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in all_rows:
            row = dict(row)
            if isinstance(row.get("source_period"), (dict, list)):
                row["source_period"] = json.dumps(row["source_period"], ensure_ascii=False, separators=(",", ":"))
            writer.writerow(row)
    tmp_csv.replace(csv_path)

    con = duckdb.connect(str(STAGING_DB))
    try:
        con.execute("""
            CREATE TABLE world_bank_expansion AS
            SELECT * REPLACE (
                TRY_CAST(year AS INTEGER) AS year,
                TRY_CAST(value AS DOUBLE) AS value,
                TRY_CAST(provider_decimal AS INTEGER) AS provider_decimal
            )
            FROM read_csv(?, header=true, all_varchar=true, nullstr='')
        """, [str(csv_path)])
        row_count = con.execute("SELECT COUNT(*) FROM world_bank_expansion").fetchone()[0]
        unique_keys, duplicate_groups = con.execute("""
            SELECT
              (SELECT COUNT(*) FROM (
                 SELECT country_code, indicator_code, year
                 FROM world_bank_expansion GROUP BY ALL
               )),
              (SELECT COUNT(*) FROM (
                 SELECT country_code, indicator_code, year
                 FROM world_bank_expansion GROUP BY ALL HAVING COUNT(*) > 1
               ))
        """).fetchone()
        if row_count != len(all_rows) or duplicate_groups:
            raise ValueError(f"Staging integrity error: rows={row_count}/{len(all_rows)}, duplicate groups={duplicate_groups}")
        con.execute("CHECKPOINT")
    finally:
        con.close()

    after_hash = sha256(PRODUCTION_DB)
    if before_hash != after_hash:
        raise RuntimeError("Production DuckDB hash changed during staging")
    manifest = {
        "source": "World Bank Indicators API v2",
        "api_base": API,
        "documentation": "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api",
        "requested_date_range": f"{START_YEAR}:{END_YEAR}",
        "retrieved_at_utc": retrieved,
        "requested_indicators": len(INDICATORS),
        "downloaded_indicators": sum(x["status"] == "downloaded" for x in indicator_results),
        "errors": errors,
        "observations": len(all_rows),
        "unique_country_indicator_year_keys": unique_keys,
        "duplicate_key_groups": duplicate_groups,
        "null_values_preserved": sum(r["value"] is None for r in all_rows),
        "csv": csv_path.relative_to(ROOT).as_posix(),
        "csv_sha256": sha256(csv_path),
        "staging_database": STAGING_DB.relative_to(ROOT).as_posix(),
        "staging_table": "world_bank_expansion",
        "production_database_sha256_before_after": before_hash,
        "indicators": indicator_results,
    }
    manifest_path = STAGING / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in (
        "source", "requested_indicators", "downloaded_indicators", "errors", "observations",
        "unique_country_indicator_year_keys", "duplicate_key_groups", "null_values_preserved",
        "staging_database", "production_database_sha256_before_after"
    )}, ensure_ascii=False, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
