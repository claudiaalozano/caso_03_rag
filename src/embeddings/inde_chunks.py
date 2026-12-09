
from pathlib import Path
import json

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[2]

CHUNKS_DIR = ROOT / "data" / "processed" / "chunks"
DB_DIR = ROOT / "databases" / "vector"

DB_DIR.mkdir(parents=True, exist_ok=True)

FILES = [
    CHUNKS_DIR / "pdf_chunks.jsonl",
    CHUNKS_DIR / "wikipedia_chunks.jsonl"
]

MODEL_NAME = "intfloat/multilingual-e5-small"
COLLECTION_NAME = "economic_history_e5_v1"

BATCH_SIZE = 32
MAX_TEXT_TOKENS = 480
TOKEN_OVERLAP = 60

# 1. Cargar modelo local
print("Cargando modelo de embeddings...")

model = SentenceTransformer(MODEL_NAME)
tokenizer = model.tokenizer

# 2. Conectar con ChromaDB
client = chromadb.PersistentClient(
    path=str(DB_DIR)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)

# 3. Dividir chunks demasiado largos por tokens
def split_by_tokens(text):
    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False
    )

    step = MAX_TEXT_TOKENS - TOKEN_OVERLAP

    for start in range(0, len(token_ids), step):
        end = min(start + MAX_TEXT_TOKENS, len(token_ids))

        part = tokenizer.decode(
            token_ids[start:end],
            skip_special_tokens=True
        ).strip()

        if part:
            yield part

        if end == len(token_ids):
            break

# 4. Guardar un lote de embeddings
def save_batch(records):
    texts = [
        "passage: " + r["text"]
        for r in records
    ]

    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    collection.upsert(
        ids=[r["id"] for r in records],
        embeddings=vectors.tolist(),
        documents=[r["text"] for r in records],
        metadatas=[r["metadata"] for r in records]
    )

# 5. Recorrer todos los archivos
batch = []
indexed = 0
original_chunks = 0
seen_ids = set()

for file in FILES:

    if not file.exists():
        raise FileNotFoundError(file)

    print(f"\nProcesando: {file.name}")

    with file.open("r", encoding="utf-8") as f:

        for line in f:
            chunk = json.loads(line)
            original_chunks += 1

            text = chunk["text"].strip()

            # Preparar metadatos comunes
            metadata = {
                "source": chunk["source"],
                "document_path": chunk["document_path"],
                "original_chunk_id": chunk["chunk_id"]
            }

            # Metadatos de PDF
            if file.name == "pdf_chunks.jsonl":
                metadata.update({
                    "document_type": "pdf",
                    "document": chunk["document"],
                    "page": int(chunk["page"])
                })

            # Metadatos de Wikipedia
            else:
                metadata.update({
                    "document_type": "wikipedia",
                    "document": chunk["title"],
                    "page_id": str(chunk["page_id"]),
                    "url": chunk["permanent_url"],
                    "revision_id": str(chunk["revision_id"])
                })

            # Adaptar a los límites del modelo
            parts = list(split_by_tokens(text))

            for part_index, part in enumerate(parts):

                record_id = (
                    f"{chunk['chunk_id']}_s{part_index}"
                )

                if record_id in seen_ids:
                    raise ValueError(
                        f"Identificador repetido: {record_id}"
                    )

                seen_ids.add(record_id)

                record_metadata = dict(metadata)
                record_metadata["segment_index"] = part_index

                batch.append({
                    "id": record_id,
                    "text": part,
                    "metadata": record_metadata
                })

                if len(batch) >= BATCH_SIZE:
                    save_batch(batch)
                    indexed += len(batch)
                    batch = []

                    if indexed % 320 == 0:
                        print(
                            f"Vectores guardados: {indexed}"
                        )

# Guardar último lote
if batch:
    save_batch(batch)
    indexed += len(batch)

print("\nINDEXACION COMPLETADA")
print("=" * 60)

print("Chunks originales:", original_chunks)
print("Vectores procesados:", indexed)
print("Registros en ChromaDB:", collection.count())
print("Modelo:", MODEL_NAME)
print("Coleccion:", COLLECTION_NAME)
print("Base vectorial:", DB_DIR)
