"""Validate already downloaded WDI staging responses without network access."""
from __future__ import annotations

import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from src.ingestion.download_world_bank_staging import (
    INDICATORS, PRODUCTION_DB, RAW, STAGING,
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_payload(path: Path) -> dict:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def main() -> int:
    STAGING.mkdir(parents=True, exist_ok=True)
    process_manifest_path = STAGING / "manifest.json"
    process_manifest = json.loads(process_manifest_path.read_text(encoding="utf-8")) if process_manifest_path.exists() else {}
    failed_codes = {item.get("indicator_code"): item.get("error") for item in process_manifest.get("errors", [])}
    rows_total = values_total = duplicate_count = 0
    output = []
    for code, requested_label in INDICATORS.items():
        stem = code.replace(".", "_")
        paths = [RAW / f"{stem}.json", RAW / f"{stem}.json.gz"]
        path = next((candidate for candidate in paths if candidate.exists()), None)
        if path is None:
            output.append({"indicator_code": code, "requested_label": requested_label,
                           "status": "api_error" if code in failed_codes else "pending",
                           "error": failed_codes.get(code)})
            continue
        payload = read_payload(path)
        metadata = payload.get("indicator_metadata", {})
        rows = payload.get("observations", [])
        errors = []
        if metadata.get("id") != code:
            errors.append(f"metadata id mismatch: {metadata.get('id')!r}")
        if any(row.get("indicator_code") != code for row in rows):
            errors.append("one or more observations have a different indicator code")
        keys = [
            (row.get("country_code") or row.get("country"), row.get("indicator_code"), row.get("year"))
            for row in rows
        ]
        duplicates = len(keys) - len(set(keys))
        duplicate_count += duplicates
        count_non_null = sum(row.get("value") is not None for row in rows)
        rows_total += len(rows)
        values_total += count_non_null
        output.append({
            "indicator_code": code,
            "requested_label": requested_label,
            "api_label": metadata.get("name"),
            "source_organization": metadata.get("sourceOrganization"),
            "source_note": metadata.get("sourceNote"),
            "api_last_updated": next((p.get("lastupdated") for p in payload.get("pages", []) if p.get("lastupdated")), None),
            "observations": len(rows),
            "non_null_values": count_non_null,
            "null_values": len(rows) - count_non_null,
            "unique_entities": len({key[0] for key in keys}),
            "year_min": min((row["year"] for row in rows), default=None),
            "year_max": max((row["year"] for row in rows), default=None),
            "duplicate_keys": duplicates,
            "status": "validated" if not errors and not duplicates else "validation_error",
            "errors": errors,
            "raw_file": path.relative_to(PRODUCTION_DB.parents[2]).as_posix(),
            "raw_sha256": sha256(path),
            "metadata_url": payload.get("indicator_metadata_url"),
            "response_urls": [page.get("url") for page in payload.get("pages", [])],
        })

    staging_db_report = None
    staging_db = PRODUCTION_DB.parent / "economic_history_staging.duckdb"
    if staging_db.exists():
        con = duckdb.connect(str(staging_db), read_only=True)
        try:
            row_count = con.execute("SELECT COUNT(*) FROM world_bank_expansion").fetchone()[0]
            unique_key_count, duplicate_groups = con.execute("""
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
            staging_db_report = {
                "path": staging_db.relative_to(PRODUCTION_DB.parents[2]).as_posix(),
                "table": "world_bank_expansion", "rows": row_count,
                "unique_country_indicator_year_keys": unique_key_count,
                "duplicate_key_groups": duplicate_groups,
            }
        finally:
            con.close()

    api_error_codes = [item["indicator_code"] for item in output if item["status"] == "api_error"]
    pending_codes = [item["indicator_code"] for item in output if item["status"] == "pending"]
    raw_coverage_count = sum(item.get("observations", 0) for item in output)
    staging_db_matches_raw = staging_db_report is None or staging_db_report["rows"] == raw_coverage_count
    report = {
        "source": "World Bank Indicators API v2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "complete": all(item["status"] == "validated" for item in output),
        "requested_indicators": len(INDICATORS),
        "validated_indicators": sum(item["status"] == "validated" for item in output),
        "pending_indicators": pending_codes,
        "api_error_indicators": api_error_codes,
        "observations": rows_total,
        "non_null_values": values_total,
        "null_values": rows_total - values_total,
        "duplicate_key_count": duplicate_count,
        "staging_database": staging_db_report,
        "staging_database_matches_raw": staging_db_matches_raw,
        "production_database_sha256": sha256(PRODUCTION_DB),
        "indicators": output,
        "note": "The validator reads raw responses and the existing staging table in read-only mode; it does not write to DuckDB.",
    }
    target = STAGING / "partial_manifest.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if process_manifest_path.exists() and staging_db_report is not None:
        process_manifest["unique_country_indicator_year_keys"] = staging_db_report["unique_country_indicator_year_keys"]
        process_manifest["duplicate_key_groups"] = staging_db_report["duplicate_key_groups"]
        process_manifest["integrity_validation"] = {
            "raw_indicator_records": raw_coverage_count,
            "staging_database_records": staging_db_report["rows"],
            "record_counts_match": staging_db_matches_raw,
            "unique_country_indicator_year_keys": staging_db_report["unique_country_indicator_year_keys"],
            "duplicate_key_groups": staging_db_report["duplicate_key_groups"],
            "production_database_sha256_after": report["production_database_sha256"],
        }
        process_manifest_path.write_text(json.dumps(process_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "complete", "requested_indicators", "validated_indicators", "pending_indicators", "api_error_indicators",
        "observations", "non_null_values", "null_values", "duplicate_key_count",
        "staging_database", "staging_database_matches_raw", "production_database_sha256",
    )}, ensure_ascii=False, indent=2))
    return 0 if duplicate_count == 0 and not any(item["status"] == "validation_error" for item in output) else 1


if __name__ == "__main__":
    raise SystemExit(main())
