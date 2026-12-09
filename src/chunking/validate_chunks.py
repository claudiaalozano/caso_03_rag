
from pathlib import Path
from collections import Counter, defaultdict
import json

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed"
    / "chunks" / "pdf_chunks.jsonl"
)

CHUNK_SIZE = 550
OVERLAP = 90

if not FILE.exists():
    raise FileNotFoundError(FILE)

ids = set()
errors = []
source_counts = Counter()
page_chunks = defaultdict(list)

total = 0
min_words = float("inf")
max_words = 0

with FILE.open("r", encoding="utf-8") as f:

    for line_number, line in enumerate(f, start=1):

        try:
            chunk = json.loads(line)

            required = [
                "chunk_id",
                "document_id",
                "document",
                "document_path",
                "source",
                "page",
                "page_start",
                "page_end",
                "chunk_index",
                "word_start",
                "word_end",
                "text"
            ]

            missing = [
                key for key in required
                if key not in chunk
            ]

            if missing:
                raise ValueError(
                    f"Faltan campos: {missing}"
                )

            chunk_id = chunk["chunk_id"]

            if chunk_id in ids:
                raise ValueError(
                    f"ID duplicado: {chunk_id}"
                )

            ids.add(chunk_id)

            words = chunk["text"].split()
            n_words = len(words)

            if n_words == 0:
                raise ValueError("Chunk vacío")

            if n_words > CHUNK_SIZE:
                raise ValueError(
                    f"Chunk demasiado largo: {n_words}"
                )

            if (
                chunk["page"] != chunk["page_start"]
                or chunk["page"] != chunk["page_end"]
            ):
                raise ValueError(
                    "Referencia de página inconsistente"
                )

            if chunk["page"] < 1:
                raise ValueError(
                    "Número de página inválido"
                )

            if (
                chunk["word_end"] - chunk["word_start"]
                != n_words
            ):
                raise ValueError(
                    "Posiciones de palabras inconsistentes"
                )

            key = (
                chunk["document_id"],
                chunk["page"]
            )

            page_chunks[key].append(chunk)

            source_counts[chunk["source"]] += 1
            total += 1

            min_words = min(min_words, n_words)
            max_words = max(max_words, n_words)

        except Exception as e:
            errors.append(
                f"Línea {line_number}: {e}"
            )

# Comprobar solapamiento entre chunks
for key, chunks in page_chunks.items():

    chunks.sort(
        key=lambda c: c["chunk_index"]
    )

    for i, current in enumerate(chunks):

        if current["chunk_index"] != i:
            errors.append(
                f"{key}: índice de chunk incorrecto"
            )

        if i == 0:
            if current["word_start"] != 0:
                errors.append(
                    f"{key}: primer chunk no empieza en cero"
                )
            continue

        previous = chunks[i - 1]

        overlap = (
            previous["word_end"]
            - current["word_start"]
        )

        if overlap != OVERLAP:
            errors.append(
                f"{key}: solapamiento {overlap}, "
                f"esperado {OVERLAP}"
            )

        previous_words = previous["text"].split()
        current_words = current["text"].split()

        if previous_words[-OVERLAP:] != current_words[:OVERLAP]:
            errors.append(
                f"{key}: texto solapado no coincide"
            )

print("\nVALIDACION DE CHUNKS")
print("=" * 60)

print("Chunks:", total)
print("IDs únicos:", len(ids))
print("Páginas con texto:", len(page_chunks))
print("Mínimo de palabras:", min_words if total else 0)
print("Máximo de palabras:", max_words)
print("Errores:", len(errors))

print("\nCHUNKS POR FUENTE:")
for source, count in sorted(source_counts.items()):
    print(f"{source}: {count}")

if errors:
    print("\nPRIMEROS ERRORES:")
    for error in errors[:20]:
        print("-", error)
else:
    print("\nTODOS LOS CHUNKS SON VALIDOS")
