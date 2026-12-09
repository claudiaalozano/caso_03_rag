
from pathlib import Path
from collections import Counter
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]

WIKI_DIR = ROOT / "data" / "raw" / "wikipedia"
INDEX_FILE = ROOT / "data" / "metadata" / "wikipedia_index.json"

OUTPUT_DIR = ROOT / "data" / "processed" / "chunks"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "wikipedia_chunks.jsonl"

CHUNK_SIZE = 550
OVERLAP = 90

if OVERLAP >= CHUNK_SIZE:
    raise ValueError("El solapamiento debe ser menor que el chunk")

# 1. Leer los metadatos originales
with INDEX_FILE.open("r", encoding="utf-8") as f:
    index = json.load(f)

if not isinstance(index, dict):
    raise ValueError("El indice de Wikipedia debe ser un diccionario")

# 2. Organizar los registros por ruta del archivo
metadata_by_path = {}

for record in index.values():
    relative_path = Path(record["file"]).as_posix()
    metadata_by_path[relative_path] = record


# Buscar todos los TXT disponibles
all_files = sorted(WIKI_DIR.rglob("*.txt"))

# Procesar solamente archivos con metadatos registrados
files = [
    file for file in all_files
    if file.relative_to(ROOT).as_posix()
    in metadata_by_path
]

# Identificar archivos adicionales
ignored_files = [
    file for file in all_files
    if file.relative_to(ROOT).as_posix()
    not in metadata_by_path
]

print("\nARCHIVOS DE WIKIPEDIA")
print("=" * 60)
print("TXT encontrados:", len(all_files))
print("TXT con metadatos:", len(files))
print("TXT ignorados:", len(ignored_files))

for file in ignored_files:
    print("Ignorado:", file.relative_to(ROOT))

if len(files) != 100:
    raise ValueError(
        f"Esperabamos 100 articulos con metadatos, "
        f"encontramos {len(files)}"
    )

def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()

def split_chunks(text):
    words = text.split()
    step = CHUNK_SIZE - OVERLAP

    for start in range(0, len(words), step):
        end = min(start + CHUNK_SIZE, len(words))

        yield " ".join(words[start:end]), start, end

        if end == len(words):
            break

total_chunks = 0
categories = Counter()
ids = set()

# 3. Crear los fragmentos
with OUTPUT_FILE.open("w", encoding="utf-8") as output:

    for file in files:
        relative_path = file.relative_to(ROOT).as_posix()

        if relative_path not in metadata_by_path:
            raise ValueError(
                f"Sin metadatos para: {relative_path}"
            )

        metadata = metadata_by_path[relative_path]

        original_text = file.read_text(encoding="utf-8")

        # Verificar integridad del texto original
        original_hash = hashlib.sha256(
            original_text.encode("utf-8")
        ).hexdigest()

        expected_hash = metadata.get("content_sha256")

        if expected_hash and original_hash != expected_hash:
            raise ValueError(
                f"Hash diferente en {relative_path}"
            )

        text = clean_text(original_text)

        if not text:
            raise ValueError(f"Articulo vacio: {relative_path}")

        article_id = str(metadata["page_id"])
        topic = metadata.get("topic") or "sin_categoria"

        article_chunks = 0

        for chunk_index, (chunk_text, start, end) in enumerate(
            split_chunks(text)
        ):
            chunk_id = f"wiki_{article_id}_c{chunk_index}"

            if chunk_id in ids:
                raise ValueError(f"ID duplicado: {chunk_id}")

            ids.add(chunk_id)

            chunk = {
                "chunk_id": chunk_id,
                "document_id": article_id,
                "document_type": "wikipedia",
                "title": metadata["title"],
                "source": "English Wikipedia",
                "topic": topic,
                "page_id": article_id,
                "page": None,
                "chunk_index": chunk_index,
                "word_start": start,
                "word_end": end,
                "text": chunk_text,
                "url": metadata["url"],
                "permanent_url": metadata["permanent_url"],
                "revision_id": metadata["revision_id"],
                "revision_timestamp": metadata[
                    "revision_timestamp"
                ],
                "language": metadata["language"],
                "license": metadata["license"],
                "document_path": relative_path
            }

            output.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

            total_chunks += 1
            article_chunks += 1
            categories[topic] += 1

        print(
            f"{metadata['title']}: {article_chunks} chunks"
        )

print("\nCHUNKING DE WIKIPEDIA COMPLETADO")
print("=" * 60)

print("Articulos procesados:", len(files))
print("Chunks generados:", total_chunks)
print("IDs unicos:", len(ids))
print("Tamano maximo:", CHUNK_SIZE, "palabras")
print("Solapamiento:", OVERLAP, "palabras")

print("\nCHUNKS POR CATEGORIA:")
for topic, count in sorted(categories.items()):
    print(f"{topic}: {count}")

print("\nArchivo generado:", OUTPUT_FILE)
