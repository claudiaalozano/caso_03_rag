from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "data" / "processed" / "pdf"

results = []

for file in PDF_DIR.rglob("*.json"):
    doc = json.loads(file.read_text(encoding="utf-8"))

    empty = []
    short = []

    for page in doc["pages"]:
        text = page["text"].strip()

        if not text:
            empty.append(page["page"])
        elif len(text) < 100:
            short.append(page["page"])

    results.append({
        "document": doc["filename"],
        "total": len(doc["pages"]),
        "empty": len(empty),
        "short": len(short),
        "empty_pages": empty,
    })

results.sort(
    key=lambda x: x["empty"],
    reverse=True
)

print("\nDOCUMENTOS CON MAS PAGINAS VACIAS\n")

for r in results:
    if r["empty"] > 0:
        print(
            f"{r['document']}\n"
            f"  Total: {r['total']} | "
            f"Vacias: {r['empty']} | "
            f"Cortas: {r['short']}\n"
            f"  Paginas vacias: {r['empty_pages']}\n"
        )