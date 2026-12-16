"""Download 50 additional English Wikipedia articles, avoiding existing pages.

This is a one-off, resumable corpus-expansion script. It uses only the official
MediaWiki API and writes new files alongside the existing raw Wikipedia corpus.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = ROOT / "data/metadata/wikipedia_index.json"
RAW_ROOT = ROOT / "data/raw/wikipedia"
API_URL = "https://en.wikipedia.org/w/api.php"
LICENSE = "CC BY-SA 4.0 (ver condiciones y atribución en Wikimedia)"
TARGET = 50

# Candidate list balances wars/reconstruction, energy, institutions, technology,
# and country histories. Existing page IDs and content hashes are excluded below.
CANDIDATES = [
    ("wars_and_reconstruction", "Economic history of World War II"),
    ("wars_and_reconstruction", "Treaty of Versailles"),
    ("wars_and_reconstruction", "Dawes Plan"),
    ("wars_and_reconstruction", "Young Plan"),
    ("wars_and_reconstruction", "Locarno Treaties"),
    ("wars_and_reconstruction", "World War II reparations"),
    ("wars_and_reconstruction", "German rearmament"),
    ("wars_and_reconstruction", "Lend-Lease"),
    ("wars_and_reconstruction", "War economy of the United States"),
    ("wars_and_reconstruction", "Home front during World War II"),
    ("wars_and_reconstruction", "Post-war economic boom"),
    ("wars_and_reconstruction", "Comecon"),
    ("wars_and_reconstruction", "Eastern Bloc economies"),
    ("wars_and_reconstruction", "Soviet economic reforms"),
    ("wars_and_reconstruction", "Great Leap Forward"),
    ("wars_and_reconstruction", "European Coal and Steel Community"),
    ("wars_and_reconstruction", "Treaty of Rome"),
    ("wars_and_reconstruction", "Suez Crisis"),
    ("wars_and_reconstruction", "Yom Kippur War"),
    ("wars_and_reconstruction", "Iranian Revolution"),
    ("energy_and_geopolitics", "Organization of the Petroleum Exporting Countries"),
    ("energy_and_geopolitics", "1979 energy crisis"),
    ("energy_and_geopolitics", "1980s oil glut"),
    ("energy_and_geopolitics", "2000s energy crisis"),
    ("energy_and_geopolitics", "Energy crisis"),
    ("energy_and_geopolitics", "Oil price shock"),
    ("energy_and_geopolitics", "Energy policy"),
    ("energy_and_geopolitics", "Gulf War"),
    ("economic_history_by_country", "Economic history of South Africa"),
    ("economic_history_by_country", "Economic history of Nigeria"),
    ("economic_history_by_country", "Economic history of Australia"),
    ("economic_history_by_country", "Economic history of Canada"),
    ("economic_history_by_country", "Economic history of Greece"),
    ("economic_history_by_country", "Economic history of Poland"),
    ("economic_history_by_country", "Economic history of Turkey"),
    ("economic_history_by_country", "Economic history of Indonesia"),
    ("economic_history_by_country", "Economic history of Singapore"),
    ("economic_history_by_country", "Economic history of Taiwan"),
    ("economic_history_by_country", "Economic history of Vietnam"),
    ("economic_history_by_country", "Economic history of Israel"),
    ("economic_history_by_country", "Economic history of Nigeria"),
    ("global_trade_and_development", "Fordism"),
    ("global_trade_and_development", "Post-Fordism"),
    ("global_trade_and_development", "Financialization"),
    ("global_trade_and_development", "Neoliberalism"),
    ("global_trade_and_development", "Great Moderation"),
    ("global_trade_and_development", "Black Monday (1987)"),
    ("global_trade_and_development", "Automation"),
    ("global_trade_and_development", "Information technology"),
    ("global_trade_and_development", "History of computing hardware"),
    ("global_trade_and_development", "Multinational corporation"),
    ("global_trade_and_development", "Foreign aid"),
    ("global_trade_and_development", "Economic development"),
    ("global_trade_and_development", "World-systems theory"),
    ("global_trade_and_development", "Terms of trade"),
    ("global_trade_and_development", "Financial crisis"),
    ("crises_and_recessions", "European debt crisis"),
    ("crises_and_recessions", "Latin American debt crisis"),
    ("crises_and_recessions", "1980s Latin American debt crisis"),
    ("institutions_and_europe", "European Stability Mechanism"),
    ("institutions_and_europe", "European Free Trade Association"),
    ("institutions_and_europe", "European integration"),
    ("monetary_systems", "Currency crisis"),
    ("monetary_systems", "Floating exchange rate"),
]


def slugify(title: str) -> str:
    text = unicodedata.normalize("NFKD", title)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")[:100] or "article"


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": "EconomicHistoryRAG/1.0 (educational research; corpus expansion)",
        "Accept": "application/json",
    })
    s.mount("https://", HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",), respect_retry_after_header=True,
    )))
    return s


def fetch(s: requests.Session, title: str) -> dict:
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "titles": title, "redirects": "1", "prop": "extracts|revisions|info",
        "explaintext": "1", "exsectionformat": "wiki", "rvprop": "ids|timestamp",
        "rvlimit": "1", "inprop": "url", "maxlag": "5",
    }
    response = s.get(API_URL, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError(json.dumps(data["error"], ensure_ascii=False))
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        raise LookupError("missing page")
    page = pages[0]
    rev = (page.get("revisions") or [{}])[0]
    body = page.get("extract", "")
    if not body.strip() or not page.get("pageid") or not rev.get("revid"):
        raise ValueError("missing extract/pageid/revision")
    canonical = page["title"]
    return {
        "requested_title": title, "title": canonical, "page_id": int(page["pageid"]),
        "revision_id": int(rev["revid"]), "revision_timestamp": rev.get("timestamp"),
        "url": page.get("fullurl") or "https://en.wikipedia.org/wiki/" + quote(canonical.replace(" ", "_")),
        "permanent_url": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}",
        "language": "en", "source": "English Wikipedia", "license": LICENSE,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "content_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "characters": len(body), "text": body,
    }


def main() -> int:
    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    existing_pages = {str(v.get("page_id")) for v in index.values() if v.get("page_id") is not None}
    existing_hashes = {v.get("content_sha256") for v in index.values() if v.get("content_sha256")}
    existing_titles = {v.get("title", "").casefold() for v in index.values()}
    seen_candidate = set()
    failures = []
    added = []
    client = session()
    for topic, requested in CANDIDATES:
        if len(added) >= TARGET:
            break
        if requested.casefold() in existing_titles or requested.casefold() in seen_candidate:
            continue
        seen_candidate.add(requested.casefold())
        try:
            article = fetch(client, requested)
            pid = str(article["page_id"])
            if pid in existing_pages:
                failures.append({"title": requested, "resolved": article["title"], "reason": "existing page_id/redirect"})
                continue
            if article["title"].casefold() in existing_titles:
                failures.append({"title": requested, "resolved": article["title"], "reason": "existing canonical title"})
                continue
            if article["content_sha256"] in existing_hashes:
                failures.append({"title": requested, "resolved": article["title"], "reason": "exact content duplicate"})
                continue
            if any(a["page_id"] == article["page_id"] or a["content_sha256"] == article["content_sha256"] for a in added):
                failures.append({"title": requested, "resolved": article["title"], "reason": "duplicate among candidates"})
                continue
            article["topic"] = topic
            filename = f"{pid}_{slugify(article['title'])}.txt"
            relative = Path("data/raw/wikipedia") / topic / filename
            destination = ROOT / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(article.pop("text"), encoding="utf-8", newline="")
            article["file"] = relative.as_posix()
            key = f"{topic}/{article['title']}"
            index[key] = article
            existing_pages.add(pid)
            existing_titles.add(article["title"].casefold())
            existing_hashes.add(article["content_sha256"])
            added.append({"key": key, **article})
            INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"ADDED {len(added):02d}/50 | {article['title']} | page={pid} | chars={article['characters']}", flush=True)
        except requests.RequestException as exc:
            failures.append({"title": requested, "reason": f"network: {type(exc).__name__}: {exc}"})
        except (ValueError, RuntimeError, LookupError) as exc:
            failures.append({"title": requested, "reason": f"{type(exc).__name__}: {exc}"})
        time.sleep(0.7)
    report = {"target": TARGET, "added_count": len(added), "articles": added, "excluded_or_failed": failures}
    output = ROOT / "data/metadata/wikipedia_expansion_download.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"RESULT added={len(added)} candidates={len(CANDIDATES)} exclusions_or_failures={len(failures)} report={output}")
    return 0 if len(added) == TARGET else 2


if __name__ == "__main__":
    raise SystemExit(main())
