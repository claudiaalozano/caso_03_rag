
from pathlib import Path
from collections import Counter
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]

INPUT_DIR = ROOT / "data" / "processed" / "pdf"
OUTPUT_DIR = ROOT / "data" / "processed" / "chunks"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "pdf_chunks.jsonl"

CHUNK_SIZE = 550
CHUNK_OVERLAP = 90

if CHUNK_OVERLAP >= CHUNK_SIZE:
    raise ValueError(
        "El solapamiento debe ser menor que el tamano"
    )

files = sorted(INPUT_DIR.rglob("*.json"))

if not files:
    raise FileNotFoundError(
        "No se encontraron JSON de PDF"
    )

source_counts = Counter()
total_chunks = 0
empty_pages = 0
short_pages = 0

def clean_text(text):
    # Normalizar espacios sin alterar las palabras
    return re.sub(r"\s+", " ", text).strip()

def split_into_chunks(text):
    words = text.split()

    if not words:
        return

    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(words), step):
        end = min(start + CHUNK_SIZE, len(words))

        chunk_text = " ".join(words[start:end])

        if chunk_text:
            yield chunk_text, start, end

        if end == len(words):
            break

with OUTPUT_FILE.open("w", encoding="utf-8") as output:

    for file in files:
        with file.open("r", encoding="utf-8") as f:
            document = json.load(f)

        source = document["source"]
        filename = document["filename"]

        document_path = str(
            file.relative_to(INPUT_DIR)
        ).replace("\\", "/")

        document_id = document.get("document_id") or hashlib.sha256(
            document_path.encode("utf-8")
        ).hexdigest()[:16]

        document_chunks = 0

        if document.get('sections'):
            from src.chunking.create_structured_chunks import locations
            page_rows = (dict(location, text=text) for text, location in locations(document))
        else:
            page_rows = document['pages']
        for page_data in page_rows:
            page_number = page_data["page"]
            text = clean_text(page_data["text"])

            if not text:
                empty_pages += 1
                continue

            if len(text) < 100:
                short_pages += 1

            for index, (chunk_text, start, end) in enumerate(
                split_into_chunks(text)
            ):
                chunk_id = (
                    f"{page_data.get('section_id', document_id)}_p{page_number}_c{index}"
                )

                chunk = {
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "document": filename,
                    "document_path": document_path,
                    "source": source,
                    "page": page_number,
                    "page_start": page_number,
                    "page_end": page_number,
                    "chunk_index": index,
                    "word_start": start,
                    "word_end": end,
                    "text": chunk_text
                }

                for field in ('section_id','section_index','section_title','section_level','section_path',
                              'chapter_title','parent_section_id','structure_source','structure_confidence',
                              'section_page_start','section_page_end'):
                    if field in page_data:
                        chunk[field] = page_data[field]
                chunk['document_type'] = 'pdf'
                for field in ('url', 'document_path'):
                    if document.get(field):
                        chunk[field] = document[field]
                output.write(
                    json.dumps(
                        chunk,
                        ensure_ascii=False
                    ) + "\n"
                )

                total_chunks += 1
                document_chunks += 1
                source_counts[source] += 1

        print(
            f"{source}/{filename}: "
            f"{document_chunks} chunks"
        )

print("\nCHUNKING COMPLETADO")
print("=" * 60)

print("Documentos procesados:", len(files))
print("Chunks generados:", total_chunks)
print("Paginas vacias omitidas:", empty_pages)
print("Paginas cortas conservadas:", short_pages)
print("Tamano maximo:", CHUNK_SIZE, "palabras")
print("Solapamiento:", CHUNK_OVERLAP, "palabras")

print("\nCHUNKS POR FUENTE:")
for source, count in sorted(source_counts.items()):
    print(f"{source}: {count}")

print("\nArchivo generado:", OUTPUT_FILE)
