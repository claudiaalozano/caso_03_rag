from pathlib import Path
import pymupdf as fitz
import json

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "data" / "processed" / "pdf"

OUTPUT.mkdir(parents=True, exist_ok=True)

for pdf_path in RAW.rglob("*.pdf"):

    source = pdf_path.parent.name
    destination = OUTPUT / source
    destination.mkdir(parents=True, exist_ok=True)

    pages = []

    with fitz.open(pdf_path) as document:
        for i, page in enumerate(document):
            pages.append({
                "page": i + 1,
                "text": page.get_text("text", sort=True)
            })

    output_path = destination / f"{pdf_path.stem}.json"

    result = {
        "source": source,
        "filename": pdf_path.name,
        "relative_path": pdf_path.relative_to(ROOT).as_posix(),
        "total_pages": len(pages),
        "pages": pages
    }

    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"OK: {pdf_path.name} ({len(pages)} páginas)")