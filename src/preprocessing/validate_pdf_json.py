
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]

PDF_DIR = ROOT / "data" / "processed" / "pdf"

if not PDF_DIR.exists():
    raise FileNotFoundError(
        f"No existe la carpeta: {PDF_DIR}"
    )

files = sorted(PDF_DIR.rglob("*.json"))

print("\nVALIDACION DE JSON EXTRAIDOS DE PDF")
print("=" * 60)

print("Archivos JSON encontrados:", len(files))

total_pages = 0
empty_pages = 0
short_pages = 0
errors = []
page_numbering = set()

for file in files:

    try:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Comprobar metadatos del documento
        required = [
            "source",
            "filename",
            "total_pages",
            "pages"
        ]

        missing = [
            key for key in required
            if key not in data
        ]

        if missing:
            raise ValueError(
                f"Faltan campos: {missing}"
            )

        pages = data["pages"]

        if not isinstance(pages, list):
            raise ValueError(
                "'pages' debe ser una lista"
            )

        if len(pages) != data["total_pages"]:
            raise ValueError(
                "El numero de paginas no coincide"
            )

        page_numbers = []

        for page in pages:

            if "page" not in page or "text" not in page:
                raise ValueError(
                    "Una pagina no tiene page o text"
                )

            if not isinstance(page["page"], int):
                raise ValueError(
                    "Numero de pagina no entero"
                )

            if not isinstance(page["text"], str):
                raise ValueError(
                    "El texto no es una cadena"
                )

            page_numbers.append(page["page"])

            text = page["text"].strip()

            total_pages += 1

            if not text:
                empty_pages += 1

            elif len(text) < 100:
                short_pages += 1

        # Comprobar que los numeros son consecutivos
        if page_numbers:

            first = page_numbers[0]
            page_numbering.add(first)

            expected = list(
                range(first, first + len(pages))
            )

            if page_numbers != expected:
                raise ValueError(
                    "Numeracion de paginas no consecutiva"
                )

            if first not in (0, 1):
                raise ValueError(
                    f"Primera pagina inesperada: {first}"
                )

    except Exception as e:
        errors.append({
            "file": str(file.relative_to(ROOT)),
            "error": str(e)
        })

print("\nRESULTADOS")
print("=" * 60)

print("Documentos:", len(files))
print("Paginas:", total_pages)
print("Paginas vacias:", empty_pages)
print("Paginas con menos de 100 caracteres:", short_pages)
print("Numeracion inicial detectada:", sorted(page_numbering))
print("Errores:", len(errors))

if errors:
    print("\nDETALLE DE ERRORES")

    for error in errors[:20]:
        print(
            error["file"],
            "->",
            error["error"]
        )

else:
    print("\nTODOS LOS JSON TIENEN UNA ESTRUCTURA VALIDA")
