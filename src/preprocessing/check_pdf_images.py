from pathlib import Path
import json
import pymupdf

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed" / "pdf"

total_blank = 0
with_images = 0
with_drawings = 0
without_graphics = 0

for json_path in PROCESSED.rglob("*.json"):

    data = json.loads(
        json_path.read_text(encoding="utf-8")
    )

    pdf_path = ROOT / data["relative_path"]

    if not pdf_path.exists():
        print(f"PDF no encontrado: {pdf_path}")
        continue

    with pymupdf.open(pdf_path) as pdf:

        for page_data in data["pages"]:

            if page_data["text"].strip():
                continue

            total_blank += 1

            page_num = page_data["page"]
            page = pdf[page_num - 1]

            images = len(page.get_images(full=True))
            drawings = len(page.get_drawings())

            if images > 0:
                with_images += 1
                status = "IMAGENES"
            elif drawings > 0:
                with_drawings += 1
                status = "GRAFICOS VECTORIALES"
            else:
                without_graphics += 1
                status = "SIN ELEMENTOS DETECTADOS"

            print(
                f"{data['filename']} | "
                f"Pagina {page_num} | "
                f"{status}"
            )

print("\nRESUMEN")
print("Paginas sin texto:", total_blank)
print("Con imagenes:", with_images)
print("Con dibujos vectoriales (sin imagenes):", with_drawings)
print("Sin elementos detectados:", without_graphics)