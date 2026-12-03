from pathlib import Path
import json
import pymupdf

ROOT = Path(__file__).resolve().parents[2]

PROCESSED = ROOT / "data" / "processed" / "pdf"
OUTPUT = ROOT / "data" / "processed" / "review_pages"

OUTPUT.mkdir(parents=True, exist_ok=True)

count = 0

for json_path in PROCESSED.rglob("*.json"):

    data = json.loads(
        json_path.read_text(encoding="utf-8")
    )

    pdf_path = ROOT / data["relative_path"]

    with pymupdf.open(pdf_path) as pdf:

        for page_data in data["pages"]:

            if page_data["text"].strip():
                continue

            page_num = page_data["page"]
            page = pdf[page_num - 1]

            images = page.get_images(full=True)
            drawings = page.get_drawings()

            if not images and not drawings:
                continue

            folder = OUTPUT / pdf_path.stem
            folder.mkdir(parents=True, exist_ok=True)

            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(1.5, 1.5),
                alpha=False
            )

            output_path = folder / f"page_{page_num:03d}.png"
            pix.save(output_path)

            count += 1
            print(f"Guardada: {pdf_path.name} - pagina {page_num}")

print(f"\nTotal de paginas para revisar: {count}")