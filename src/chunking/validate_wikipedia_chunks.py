
from pathlib import Path
from collections import defaultdict
import json

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed"
    / "chunks" / "wikipedia_chunks.jsonl"
)

INDEX_FILE = (
    ROOT / "data" / "metadata"
    / "wikipedia_index.json"
)

CHUNK_SIZE = 550
OVERLAP = 90

with INDEX_FILE.open("r", encoding="utf-8") as f:
    index = json.load(f)

expected_ids = {
    str(record["page_id"])
    for record in index.values()
}

ids = set()
articles = defaultdict(list)
errors = []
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
                "title",
                "page_id",
                "chunk_index",
                "word_start",
                "word_end",
                "text",
                "url",
                "permanent_url",
                "revision_id",
                "document_path"
            ]

            missing = [
                key for key in required
                if key not in chunk
            ]

            if missing:
                raise ValueError(f"Faltan campos: {missing}")

            chunk_id = chunk["chunk_id"]
            article_id = str(chunk["page_id"])

            if chunk_id in ids:
                raise ValueError(f"ID duplicado: {chunk_id}")

            if article_id not in expected_ids:
                raise ValueError(
                    f"Articulo no registrado: {article_id}"
                )

            if not chunk["permanent_url"]:
                raise ValueError("Falta URL permanente")

            if chunk["page"] is not None:
                raise ValueError(
                    "Wikipedia no debe tener numero de pagina PDF"
                )

            words = chunk["text"].split()
            n_words = len(words)

            if not 1 <= n_words <= CHUNK_SIZE:
                raise ValueError(
                    f"Tamano de chunk invalido: {n_words}"
                )

            if (
                chunk["word_end"] - chunk["word_start"]
                != n_words
            ):
                raise ValueError(
                    "Posiciones de palabras inconsistentes"
                )

            ids.add(chunk_id)
            articles[article_id].append(chunk)

            total += 1
            min_words = min(min_words, n_words)
            max_words = max(max_words, n_words)

        except Exception as e:
            errors.append(f"Linea {line_number}: {e}")

# Verificar que esten los 100 articulos
missing_articles = expected_ids - set(articles)

if missing_articles:
    errors.append(
        f"Faltan {len(missing_articles)} articulos"
    )

# Comprobar solapamiento
for article_id, chunks in articles.items():

    chunks.sort(key=lambda c: c["chunk_index"])

    for i, current in enumerate(chunks):

        if current["chunk_index"] != i:
            errors.append(
                f"{article_id}: indice incorrecto"
            )

        if i == 0:
            if current["word_start"] != 0:
                errors.append(
                    f"{article_id}: inicio incorrecto"
                )
            continue

        previous = chunks[i - 1]

        overlap = (
            previous["word_end"]
            - current["word_start"]
        )

        if overlap != OVERLAP:
            errors.append(
                f"{article_id}: solapamiento {overlap}"
            )

        if (
            previous["text"].split()[-OVERLAP:]
            != current["text"].split()[:OVERLAP]
        ):
            errors.append(
                f"{article_id}: texto solapado diferente"
            )

print("\nVALIDACION DE WIKIPEDIA")
print("=" * 60)

print("Chunks:", total)
print("IDs unicos:", len(ids))
print("Articulos:", len(articles))
print("Minimo de palabras:", min_words if total else 0)
print("Maximo de palabras:", max_words)
print("Errores:", len(errors))

if errors:
    print("\nPRIMEROS ERRORES:")
    for error in errors[:20]:
        print("-", error)
else:
    print("\nTODOS LOS CHUNKS DE WIKIPEDIA SON VALIDOS")
