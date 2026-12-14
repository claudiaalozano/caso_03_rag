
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
MAX_TEXT_TOKENS = 430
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

def split_by_tokens(text, metadata):
    if metadata["document_type"] == "pdf":
        prefix = (
            f"passage: Source: {metadata['source']}. "
            f"Document: {metadata['document']}. "
            f"Page: {metadata['page']}. "
        )
    else:
        prefix = (
            "passage: Source: English Wikipedia. "
            f"Article: {metadata['document']}. "
        )

    # Tokens que ocupa la referencia más los tokens especiales
    prefix_tokens = len(
        tokenizer.encode(prefix, add_special_tokens=True)
    )

    # Reservar espacio para los metadatos y tokens especiales
    available_tokens = 512 - prefix_tokens - 16

    if available_tokens <= 0:
        raise ValueError(
            f"Los metadatos son demasiado largos: {metadata['document']}"
        )

    overlap = min(60, available_tokens // 4)
    step = available_tokens - overlap

    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False
    )

    for start in range(0, len(token_ids), step):
        end = min(start + available_tokens, len(token_ids))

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

    texts_for_embeddings = []
    original_texts = []

    for record in records:

        metadata = record["metadata"]
        text = record["text"]

        # Incluir información de procedencia
        # en el texto utilizado para el embedding.
        if metadata["document_type"] == "pdf":

            embedding_text = (
                f"passage: Source: {metadata['source']}. "
                f"Document: {metadata['document']}. "
                f"Page: {metadata['page']}. "
                f"{text}"
            )

        else:

            embedding_text = (
                f"passage: Source: English Wikipedia. "
                f"Article: {metadata['document']}. "
                f"{text}"
            )

        texts_for_embeddings.append(embedding_text)
        original_texts.append(text)

    # Comprobar que no superamos el límite del modelo.
    token_lengths = [
        len(tokenizer.encode(t, add_special_tokens=True))
        for t in texts_for_embeddings
    ]

    if max(token_lengths) > 512:
        raise ValueError(
            "Un texto supera 512 tokens incluyendo metadatos. "
            "Reduce MAX_TEXT_TOKENS antes de indexar."
        )

    # Generar embeddings
    vectors = model.encode(
        texts_for_embeddings,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    # Guardar vectores + textos + metadatos
    collection.upsert(
        ids=[r["id"] for r in records],
        embeddings=vectors.tolist(),
        documents=original_texts,
        metadatas=[
            r["metadata"]
            for r in records
        ]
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
            parts = list(split_by_tokens(text, metadata))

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
