"""Reproducible title-level audit of requested historical topics in the local wiki index."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "data/metadata/wikipedia_index.json"
OUTPUT = ROOT / "data/processed/audit/historical_wikipedia_topic_coverage.csv"

# Every topic is split into required subtopic groups. A title hit is only a
# coverage signal; it does not claim that every fact is covered in the article.
TOPICS = {
    "First World War and Versailles": (("world war i", "economic history of world war i"), ("treaty of versailles",)),
    "Second World War and reconstruction": (("world war ii", "aftermath of world war ii", "home front during world war ii"), ("reconstruction of germany", "marshall plan")),
    "Great Depression and banking crises": (("great depression", "wall street crash of 1929"), ("banking crisis", "panic of 1907", "savings and loan crisis")),
    "Cold War": (("cold war",), ("eastern bloc", "comecon")),
    "Cuban Missile Crisis": (("cuban missile crisis",),),
    "Cuban Revolution and embargo": (("cuban revolution",), ("united states embargo against cuba", "cuba embargo")),
    "Korean War": (("korean war",),),
    "Vietnam War": (("vietnam war",),),
    "Arms race": (("arms race", "nuclear arms race"),),
    "Chernobyl": (("chernobyl",),),
    "Fall of the Berlin Wall": (("fall of the berlin wall", "berlin wall"),),
    "Dissolution of the Soviet Union": (("dissolution of the soviet union", "dissolution of the ussr"),),
    "Oil crises of 1973 and 1979": (("1973 oil crisis", "oil shock of 1973"), ("1979 oil crisis",)),
    "Latin American debt crisis": (("latin american debt crisis",),),
    "Asian financial crisis": (("1997 asian financial crisis",),),
    "Global financial crisis of 2008": (("2008 financial crisis", "great recession"),),
    "European sovereign debt crisis": (("eurozone crisis",),),
    "COVID-19 economic shock": (("covid-19 recession",),),
    "War in Ukraine and economic effects": (("war in ukraine", "russian invasion of ukraine", "russo-ukrainian war"),),
    "Globalization and supply chains": (("globalization", "economic globalization"), ("supply chain",)),
    "Deglobalization": (("deglobalization",),),
    "Technology, AI and semiconductors": (("information age", "automation"), ("artificial intelligence",), ("semiconductor",)),
}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def contains_phrase(text: str, phrase: str) -> bool:
    normalized = normalize(phrase)
    return re.search(r"(?<![a-z0-9])" + re.escape(normalized) + r"(?![a-z0-9])", text) is not None


def build_report() -> list[dict[str, str]]:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    titles = sorted({str(item.get("title", "")) for item in index.values() if item.get("title")})
    rows = []
    for topic, groups in TOPICS.items():
        normalized = [(title, normalize(title)) for title in titles]
        group_hits = [[title for title, title_norm in normalized
                       if any(contains_phrase(title_norm, alias) for alias in aliases)]
                      for aliases in groups]
        hits = sorted({title for group in group_hits for title in group})
        covered = sum(bool(group) for group in group_hits)
        status = "covered by title" if covered == len(groups) else "partially covered by title" if covered else "no matching title"
        rows.append({
            "topic": topic,
            "status": status,
            "matched_titles": " | ".join(hits),
            "subtopics_found": str(covered),
            "subtopics_required": str(len(groups)),
            "title_count": str(len(hits)),
        })
    return rows


def main() -> None:
    rows = build_report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["topic", "status", "matched_titles", "subtopics_found", "subtopics_required", "title_count"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Indexed article titles: {len(json.loads(INDEX.read_text(encoding='utf-8')))}")
    print(f"Topics covered by matching titles: {sum(row['status'] == 'covered by title' for row in rows)}/{len(rows)}")
    for row in rows:
        print(f"{row['status']} ({row['subtopics_found']}/{row['subtopics_required']}): {row['topic']}: {row['matched_titles'] or '—'}")
    print(f"Report: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
