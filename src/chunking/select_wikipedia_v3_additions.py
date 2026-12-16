"""Select only new, previously unseen Wikipedia passages for V3 embeddings."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHUNKS = ROOT / "data/processed/chunks"
ALL_V3 = CHUNKS / "wikipedia_chunks_v3.jsonl"
BASE = CHUNKS / "wikipedia_chunks_v2.jsonl"
OUTPUT = CHUNKS / "wikipedia_chunks_v3_additions.jsonl"
DOWNLOAD_REPORT = ROOT / "data/metadata/wikipedia_expansion_download.json"


def main() -> None:
    report = json.loads(DOWNLOAD_REPORT.read_text(encoding="utf-8"))
    new_pages = {str(a["page_id"]) for a in report["articles"]}
    existing_texts = set()
    with BASE.open(encoding="utf-8") as file:
        for line in file:
            existing_texts.add(json.loads(line)["text"])

    chosen = []
    seen = set()
    repeated = 0
    with ALL_V3.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            is_new = str(row.get("page_id")) in new_pages
            if not is_new:
                is_new = any(str(s.get("page_id")) in new_pages for s in row.get("additional_sources", []))
            if not is_new:
                continue
            if row["text"] in existing_texts or row["text"] in seen:
                repeated += 1
                continue
            chosen.append(row)
            seen.add(row["text"])

    # Keep one full provenance record for each new passage. The complete v3
    # chunk file retains all `additional_sources`, including exact duplicates.
    with OUTPUT.open("w", encoding="utf-8", newline="\n") as out:
        for row in chosen:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({
        "new_page_ids": len(new_pages), "unique_new_chunks": len(chosen),
        "exact_text_duplicates_skipped": repeated,
        "output": OUTPUT.relative_to(ROOT).as_posix(),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
