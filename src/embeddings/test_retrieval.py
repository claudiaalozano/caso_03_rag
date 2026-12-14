
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[2]

DB_DIR = ROOT / "databases" / "vector"
COLLECTION_NAME = "economic_history_e5_v1"
MODEL_NAME = "intfloat/multilingual-e5-small"

# Cargar modelo y base vectorial
model = SentenceTransformer(MODEL_NAME)
client = chromadb.PersistentClient(path=str(DB_DIR))
collection = client.get_collection(name=COLLECTION_NAME)

print("Registros indexados:", collection.count())

# Pregunta en español
question = "¿Cuáles fueron las causas de la Gran Depresión de 1929?"

# El modelo E5 utiliza el prefijo query para búsquedas
query_vector = model.encode(
    "query: " + question,
    normalize_embeddings=True
).tolist()

# Recuperar los 5 fragmentos más similares

# Recuperar más candidatos
results = collection.query(
    query_embeddings=[query_vector],
    n_results=20,
    include=["documents", "metadatas", "distances"]
)

selected = []
counts_by_document = {}

for document, metadata, distance in zip(
    results["documents"][0],
    results["metadatas"][0],
    results["distances"][0]
):
    # Usamos el identificador original del documento,
    # no el del segmento individual.
    document_key = metadata["document_path"]

    if counts_by_document.get(document_key, 0) >= 2:
        continue

    selected.append((document, metadata, distance))

    counts_by_document[document_key] = (
        counts_by_document.get(document_key, 0) + 1
    )

    if len(selected) == 5:
        break

print("\nFRAGMENTOS SELECCIONADOS:", len(selected))

for i, (document, metadata, distance) in enumerate(
    selected,
    start=1
):
    print("\n" + "=" * 70)
    print(f"RESULTADO {i}")
    print("Documento:", metadata.get("document"))
    print("Fuente:", metadata.get("source"))
    print("Pagina:", metadata.get("page", "No aplica"))
    print("URL:", metadata.get("url", "No aplica"))
    print("Distancia:", round(distance, 4))
    print("\nTexto:")
    print(document[:900])
