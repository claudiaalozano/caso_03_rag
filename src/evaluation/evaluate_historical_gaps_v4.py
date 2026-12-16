"""Compare V1 and experimental V4 retrieval for newly covered history topics; no Claude."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import chromadb
from chromadb.config import Settings

from src import hybrid
from src import rag_documental as rag

ROOT = Path(__file__).resolve().parents[2]
V4_DB = ROOT / "databases/vector_v4_experimental"
V4_NAME = "economic_history_e5_v4_experimental"
QUESTIONS = [
    ("Cuban Missile Crisis", "Cuban Missile Crisis economic consequences and restrictions on trade"),
    ("Cuban Revolution", "Cuban Revolution economic changes and trade restrictions"),
    ("United States embargo against Cuba", "United States embargo against Cuba trade and economic effects"),
    ("Vietnam War", "Vietnam War economic costs and consequences"),
    ("Nuclear arms race", "nuclear arms race military spending and economic burden"),
    ("Chernobyl disaster", "Chernobyl disaster economic costs agriculture energy and public spending"),
    ("Fall of the Berlin Wall", "fall of the Berlin Wall economic consequences and German reunification"),
    ("Dissolution of the Soviet Union", "dissolution of the Soviet Union economic consequences output and production"),
    ("Russo-Ukrainian war (2022–present)", "Russo-Ukrainian war economic consequences energy trade and sanctions"),
    ("Deglobalization", "deglobalization trade supply chains and economic effects"),
    ("Semiconductor industry", "semiconductor industry economic development technology and global trade"),
    ("Artificial intelligence", "artificial intelligence productivity labor market and economic growth"),
]


def relevant(meta: dict, target_page_id: str) -> bool:
    return str(meta.get("page_id", "")) == str(target_page_id)


def rank_collection(collection, model, reranker, question: str):
    expanded = rag.english_query(question)
    queries = list(dict.fromkeys([question, expanded]))
    index = hybrid.index(str(collection.id), collection)
    bm25_ids = index.search(expanded, 10)
    vector_vectors = model.encode(["query: " + item for item in queries], normalize_embeddings=True).tolist()
    vector_results = collection.query(query_embeddings=vector_vectors, n_results=10, include=["metadatas"])
    vector_hits = {}
    for ids, metadatas in zip(vector_results["ids"], vector_results["metadatas"], strict=True):
        for rank, (row_id, metadata) in enumerate(zip(ids, metadatas, strict=True), start=1):
            if row_id not in vector_hits or rank < vector_hits[row_id]["rank"]:
                vector_hits[row_id] = {"id": row_id, "metadata": metadata, "rank": rank}
    vector_ranked = sorted(vector_hits.values(), key=lambda row: row["rank"])
    candidates = hybrid.retrieve(collection, model, queries, 50, 32, False)
    rerank_pairs = [(expanded, hybrid.window(row, expanded)) for row in candidates]
    scores = reranker.predict(rerank_pairs, batch_size=8, show_progress_bar=False) if rerank_pairs else []
    for row, score in zip(candidates, scores, strict=True):
        row["rerank_score"] = float(score)
        bib = rag.bibliography_like(row["text"]) or rag.normalize(row["metadata"].get("section_title") or "") in {
            "references", "external links", "bibliography", "further reading", "notes"
        }
        row["total_score"] = float(score) + 35 * row["rrf_score"] + (-5 if bib else 0)
    rrf_ranked = sorted(candidates, key=lambda row: row["rrf_score"], reverse=True)
    rerank_ranked = sorted(candidates, key=lambda row: row["total_score"], reverse=True)
    final = hybrid.select_diverse(candidates, rag.N_FINAL, per_document=rag.MAX_PER_DOCUMENT, per_section=2)
    return {
        "vector_top10": vector_ranked[:10],
        "bm25_top10": [{"id": row_id, "metadata": index.rows[row_id]["metadata"],
                         "document": index.rows[row_id]["metadata"].get("document")}
                       for row_id in bm25_ids],
        "rrf_top10": rrf_ranked[:10],
        "reranker_top10": rerank_ranked[:10],
        "context_final": final,
    }


def target_rank(rows, target_page_id):
    return next((rank for rank, row in enumerate(rows, start=1)
                 if relevant(row["metadata"], target_page_id)), None)


def summarize(per_query, key):
    vals = [row[key] for row in per_query]
    return {
        "recall_at_5": sum(v is not None and v <= 5 for v in vals) / len(vals),
        "recall_at_10": sum(v is not None and v <= 10 for v in vals) / len(vals),
        "mrr_at_10": sum((1 / v) if v is not None and v <= 10 else 0 for v in vals) / len(vals),
        "retrieved_page_count": sum(v is not None for v in vals),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="Run only the question whose expected article title contains this text")
    args = parser.parse_args()
    selected_questions = [item for item in QUESTIONS if not args.only or args.only.casefold() in item[0].casefold()]
    if not selected_questions:
        raise SystemExit("No question matched --only")
    rag.load_retriever()
    client = chromadb.PersistentClient(path=str(V4_DB), settings=Settings(anonymized_telemetry=False))
    v4 = client.get_collection(V4_NAME, embedding_function=None)
    wiki_manifest = json.loads((ROOT / "data/metadata/wikipedia_historical_gaps.json").read_text(encoding="utf-8"))
    page_id_by_title = {article["title"]: str(article["page_id"]) for article in wiki_manifest["articles"]}
    results = []
    for title, question in selected_questions:
        expected_page_id = page_id_by_title[title]
        base = rank_collection(rag.collection, rag.embedding_model, rag.reranker, question)
        expanded = rank_collection(v4, rag.embedding_model, rag.reranker, question)
        results.append({
            "expected_document": title,
            "expected_page_id": expected_page_id,
            "question": question,
            "v1": {
                "vector_target_rank": target_rank(base["vector_top10"], expected_page_id),
                "bm25_target_rank": target_rank(base["bm25_top10"], expected_page_id),
                "rrf_target_rank": target_rank(base["rrf_top10"], expected_page_id),
                "reranker_target_rank": target_rank(base["reranker_top10"], expected_page_id),
                "context_has_target": any(relevant(row["metadata"], expected_page_id) for row in base["context_final"]),
                "top10": [{"document": row["metadata"].get("document"), "section": row["metadata"].get("section_title")}
                          for row in base["reranker_top10"]],
            },
            "v4": {
                "vector_target_rank": target_rank(expanded["vector_top10"], expected_page_id),
                "bm25_target_rank": target_rank(expanded["bm25_top10"], expected_page_id),
                "rrf_target_rank": target_rank(expanded["rrf_top10"], expected_page_id),
                "reranker_target_rank": target_rank(expanded["reranker_top10"], expected_page_id),
                "context_has_target": any(relevant(row["metadata"], expected_page_id) for row in expanded["context_final"]),
                "top10": [{"document": row["metadata"].get("document"), "section": row["metadata"].get("section_title")}
                          for row in expanded["reranker_top10"]],
            },
        })
        print(f"{title}: V1 rerank={results[-1]['v1']['reranker_target_rank']} | V4 rerank={results[-1]['v4']['reranker_target_rank']} | context={results[-1]['v4']['context_has_target']}", flush=True)
    for version in ("v1", "v4"):
        for stage, key in (("rrf", "rrf_target_rank"), ("reranker", "reranker_target_rank")):
            print(version, stage, json.dumps(summarize([row[version] for row in results], key)))
        print(version, "context_target_count", sum(row[version]["context_has_target"] for row in results), "/", len(results))
    suffix = "" if not args.only else "_" + "".join(char.lower() if char.isalnum() else "_" for char in args.only).strip("_")
    out = ROOT / f"data/evaluation/historical_gaps_v4{suffix}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"claude_calls": 0, "v1_collection": rag.COLLECTION_NAME,
                               "v4_collection": V4_NAME, "questions": results}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
