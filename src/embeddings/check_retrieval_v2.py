"""Muestra los tres primeros resultados de cada consulta, sin filtros ni reranking."""
import json

if __package__:
    from .index_embeddings_v2 import TOTAL, client, collection_v2, e5
else:
    from index_embeddings_v2 import TOTAL, client, collection_v2, e5

QUESTIONS = [
    "Causas de la Gran Depresión de 1929.",
    "Objetivos del sistema de Bretton Woods.",
    "Factores económicos del crecimiento alemán en 2015.",
    "Causas de la inflación argentina de 2022.",
    "Consecuencias de la crisis del petróleo de 1973.",
]


def main():
    db = client()
    collection = collection_v2(db)
    if collection.count() != TOTAL:
        raise ValueError("V2 incompleta")
    model = e5.load_model()
    queries = model.encode(["query: " + q for q in QUESTIONS],
                           normalize_embeddings=True, show_progress_bar=False)
    e5.check_vectors(queries, len(QUESTIONS))
    result = collection.query(query_embeddings=queries, n_results=3,
                              include=["metadatas", "distances"])
    for i, question in enumerate(QUESTIONS):
        print(question)
        for j, meta in enumerate(result["metadatas"][i]):
            if meta["document_type"] == "pdf":
                location = f"p. {meta['page']}"
            else:
                location = " > ".join(json.loads(meta["section_path"])) or "Sin título"
                location = f"§{meta['section_index']} {location}"
            print(f"  {result['distances'][i][j]:.6f} | {meta['document']} | "
                  f"{location} | {result['ids'][i][j]}")


if __name__ == "__main__":
    main()
