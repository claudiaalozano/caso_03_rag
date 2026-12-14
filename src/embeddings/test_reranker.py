
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder

# --------------------------------------------------
# CONFIGURACION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

DB_DIR = ROOT / "databases" / "vector"
COLLECTION_NAME = "economic_history_e5_v1"

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"

QUESTION = "¿Cuáles fueron las causas de la Gran Depresión de 1929?"

N_CANDIDATES = 30
N_FINAL = 5
MAX_PER_DOCUMENT = 2

# --------------------------------------------------
# 1. CARGAR MODELOS
# --------------------------------------------------

print("Cargando modelo de embeddings...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)

print("Cargando reranker...")
reranker = CrossEncoder(RERANKER_MODEL, max_length=512)

# --------------------------------------------------
# 2. CONECTAR CON CHROMADB
# --------------------------------------------------

client = chromadb.PersistentClient(path=str(DB_DIR))

collection = client.get_collection(name=COLLECTION_NAME)

print("Vectores en ChromaDB:", collection.count())

# --------------------------------------------------
# 3. RECUPERAR CANDIDATOS
# --------------------------------------------------

query_embedding = embedding_model.encode(
    "query: " + QUESTION,
    normalize_embeddings=True
).tolist()

results = collection.query(
    query_embeddings=[query_embedding],
    n_results=N_CANDIDATES,
    include=["documents", "metadatas", "distances"]
)

candidates = []

for document, metadata, distance in zip(
    results["documents"][0],
    results["metadatas"][0],
    results["distances"][0]
):
    candidates.append({
        "text": document,
        "metadata": metadata,
        "distance": float(distance)
    })

print("Candidatos recuperados:", len(candidates))

if not candidates:
    raise RuntimeError("ChromaDB no devolvio candidatos.")

# --------------------------------------------------
# 4. APLICAR RERANKING
# --------------------------------------------------

pairs = [
    (QUESTION, item["text"])
    for item in candidates
]

scores = reranker.predict(
    pairs,
    batch_size=8,
    show_progress_bar=True
)

for item, score in zip(candidates, scores):
    item["rerank_score"] = float(score)

# Ordenar de mayor a menor puntuacion del reranker
ranked = sorted(
    candidates,
    key=lambda item: item["rerank_score"],
    reverse=True
)

# --------------------------------------------------
# 5. SELECCIONAR DOCUMENTOS VARIADOS
# --------------------------------------------------

selected = []
counts_by_document = {}

for item in ranked:
    metadata = item["metadata"]

    document_key = metadata.get(
        "document_path",
        metadata.get("document", "desconocido")
    )

    if counts_by_document.get(document_key, 0) >= MAX_PER_DOCUMENT:
        continue

    selected.append(item)

    counts_by_document[document_key] = (
        counts_by_document.get(document_key, 0) + 1
    )

    if len(selected) >= N_FINAL:
        break

# --------------------------------------------------
# 6. MOSTRAR RESULTADOS
# --------------------------------------------------

print("\n" + "=" * 70)
print("RESULTADOS DESPUES DEL RERANKING")
print("=" * 70)

for i, item in enumerate(selected, start=1):

    metadata = item["metadata"]

    print(f"\nRESULTADO {i}")
    print("-" * 60)

    print("Documento:", metadata.get("document"))
    print("Fuente:", metadata.get("source"))
    print("Pagina:", metadata.get("page", "No aplica"))
    print("URL:", metadata.get("url", "No aplica"))

    print("Distancia ChromaDB:", round(item["distance"], 4))
    print("Score reranker:", round(item["rerank_score"], 4))

    print("\nTexto:")
    print(item["text"][:1200])

print("\nTOTAL FRAGMENTOS SELECCIONADOS:", len(selected))
