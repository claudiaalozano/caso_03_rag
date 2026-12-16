"""Download only missing historical-context articles from the official enwiki API."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from src.ingestion.download_wikipedia_expansion import fetch, session, slugify

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "data/metadata/wikipedia_index.json"
OUT = ROOT / "data/metadata/wikipedia_historical_gaps.json"
RAW = ROOT / "data/raw/wikipedia/historical_gaps"
SOURCE_INDEX_URL = "https://en.wikipedia.org/w/api.php"
CANDIDATES = [
    ("cold_war", "Cuban Missile Crisis"),
    ("cold_war", "Cuban Revolution"),
    ("cold_war", "United States embargo against Cuba"),
    ("cold_war", "Vietnam War"),
    ("cold_war", "Nuclear arms race"),
    ("cold_war", "Chernobyl disaster"),
    ("cold_war", "Fall of the Berlin Wall"),
    ("cold_war", "Dissolution of the Soviet Union"),
    ("geopolitics_21c", "Russian invasion of Ukraine"),
    ("global_trade_and_development", "Deglobalization"),
    ("technology", "Semiconductor industry"),
    ("technology", "Economics of artificial intelligence"),
    ("technology", "Artificial intelligence"),
]


def main() -> int:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    existing_pages = {str(item.get("page_id")) for item in index.values() if item.get("page_id") is not None}
    existing_titles = {str(item.get("title", "")).casefold() for item in index.values()}
    existing_hashes = {item.get("content_sha256") for item in index.values() if item.get("content_sha256")}
    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    records = list(previous.get("articles", []))
    exclusions = list(previous.get("excluded_or_failed", []))
    attempted = {item.get("requested_title") for item in [*records, *exclusions]}
    client = session()
    for topic, requested in CANDIDATES:
        if requested in attempted:
            continue
        try:
            article = fetch(client, requested)
            page_id = str(article["page_id"])
            if page_id in existing_pages:
                exclusions.append({"requested_title": requested, "resolved_title": article["title"], "reason": "page ID already indexed (including redirect)"})
                continue
            if article["title"].casefold() in existing_titles:
                exclusions.append({"requested_title": requested, "resolved_title": article["title"], "reason": "canonical title already indexed"})
                continue
            if article["content_sha256"] in existing_hashes:
                exclusions.append({"requested_title": requested, "resolved_title": article["title"], "reason": "exact text hash already indexed"})
                continue
            article["topic"] = topic
            filename = f"{page_id}_{slugify(article['title'])}.txt"
            relative = Path("data/raw/wikipedia/historical_gaps") / topic / filename
            destination = ROOT / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(article.pop("text"), encoding="utf-8", newline="")
            article["file"] = relative.as_posix()
            index[f"{topic}/{article['title']}"] = article
            INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            existing_pages.add(page_id)
            existing_titles.add(article["title"].casefold())
            existing_hashes.add(article["content_sha256"])
            records.append({"requested_title": requested, **article})
            attempted.add(requested)
            print(f"ADDED {len(records):02}/{len(CANDIDATES)} {article['title']} page={page_id} chars={article['characters']}", flush=True)
        except (requests.RequestException, ValueError, RuntimeError, LookupError) as error:
            exclusions.append({"requested_title": requested, "reason": f"{type(error).__name__}: {error}"})
            attempted.add(requested)
        time.sleep(0.7)
    manifest = {
        "source": "English Wikipedia official MediaWiki API",
        "api_url": SOURCE_INDEX_URL,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_article_count": len(CANDIDATES),
        "added_count": len(records),
        "articles": records,
        "excluded_or_failed": exclusions,
        "unchanged_articles": "All previously indexed raw files and page IDs were left intact.",
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Added: {len(records)}; excluded/failed: {len(exclusions)}; index total: {len(index)}")
    return 0 if not exclusions else 2


if __name__ == "__main__":
    raise SystemExit(main())
