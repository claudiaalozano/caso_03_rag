"""Local, no-Claude retrieval comparison of active V1 and Wikipedia expansion V3."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/evaluation/wikipedia_expansion_v3.json"

QUESTIONS = [
    ("Treaty of Versailles reparations", "¿Qué obligaciones económicas y de reparación impuso el Tratado de Versalles a Alemania?", ["30030"]),
    ("Dawes Plan", "¿Qué problema de las reparaciones alemanas intentó resolver el Plan Dawes y mediante qué mecanismos?", ["524119"]),
    ("Young Plan and Dawes", "¿Cómo modificó el Plan Young el esquema de reparaciones asociado previamente al Plan Dawes?", ["524123", "524119"]),
    ("Comecon", "¿Qué función tuvo el COMECON en la coordinación económica del bloque socialista?", ["384307", "97477"]),
    ("Great Leap Forward", "¿Qué efectos económicos tuvo el Gran Salto Adelante en la producción china?", ["71262"]),
    ("Suez Crisis", "¿Qué consecuencias geopolíticas y energéticas tuvo la crisis de Suez?", ["58568"]),
    ("Iranian Revolution", "¿Cómo afectó la Revolución iraní al petróleo y a la economía internacional?", ["347268"]),
    ("OPEC", "¿Qué papel desempeñó la OPEP en el mercado mundial del petróleo?", ["166346"]),
    ("1980s oil glut", "¿Qué factores explican el exceso de oferta y la caída de los precios del petróleo en los años ochenta?", ["15034446"]),
    ("Energy crisis", "¿Cómo se relacionan las crisis energéticas con la seguridad del suministro y la política energética?", ["261316", "1417710"]),
    ("Fordism", "¿Cómo transformó el fordismo la producción industrial y el trabajo?", ["387109"]),
    ("Financialization", "¿Qué significa la financiarización de la economía y qué transformaciones describe?", ["14232594"]),
    ("Singapore economy", "¿Qué políticas y cambios estructurales impulsaron la transformación económica de Singapur?", ["57011"]),
    ("South Africa", "¿Cómo influyó el apartheid en la estructura económica de Sudáfrica?", ["11186404"]),
    ("European Stability Mechanism", "¿Qué función cumple el Mecanismo Europeo de Estabilidad durante las crisis de deuda?", ["31277859"]),
    ("World War II home front", "¿Cómo reorganizó Estados Unidos su producción y su economía durante la Segunda Guerra Mundial?", ["2194173"]),
    ("Great Depression baseline", "¿Qué causas originaron la Gran Depresión y cómo se propagó?", ["19283335"]),
    ("1973 oil crisis baseline", "¿Qué efectos tuvo la crisis del petróleo de 1973 sobre la economía mundial?", ["244180"]),
    ("Marshall Plan baseline", "¿Cómo contribuyó el Plan Marshall a la recuperación europea de posguerra?", ["19766"]),
    ("Bretton Woods baseline", "¿Qué instituciones y reglas estableció el sistema de Bretton Woods?", ["395888"]),
    ("2008 crisis baseline", "¿Cómo se originó la crisis financiera de 2008 y qué efectos tuvo?", ["32005855"]),
    ("IMF baseline", "¿Qué funciones cumple el Fondo Monetario Internacional en la economía mundial?", ["15251"]),
]

NEGATIVES = [
    ("out-of-domain", "¿Qué tiempo hace hoy en Tokio?"),
    ("unsupported-future-event", "¿Qué efectos tuvo la crisis financiera mundial de 2035 sobre el PIB de Nauru?"),
]


def metrics(ranked, targets):
    targets = set(targets)
    for i, item in enumerate(ranked, 1):
        if str(item["metadata"].get("page_id")) in targets:
            return 1, 1 / i
    return 0, 0.0


def main() -> None:
    os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    import torch
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import CrossEncoder, SentenceTransformer
    from src import rag_documental as r

    torch.set_num_threads(min(6, torch.get_num_threads()))
    r.embedding_model = SentenceTransformer(r.EMBEDDING_MODEL, local_files_only=True)
    r.reranker = CrossEncoder(r.RERANKER_MODEL, max_length=512, local_files_only=True)
    v1_client = chromadb.PersistentClient(path=str(ROOT / "databases/vector"),
                                          settings=Settings(anonymized_telemetry=False))
    v3_client = chromadb.PersistentClient(path=str(ROOT / "databases/vector_v3_experimental"),
                                          settings=Settings(anonymized_telemetry=False))
    collections = {
        "V1": v1_client.get_collection("economic_history_e5_v1", embedding_function=None),
        "V3": v3_client.get_collection("economic_history_e5_v3_experimental", embedding_function=None),
    }
    negative_only = "--negative-only" in sys.argv
    results = {"no_claude": True, "questions": [], "negative_controls": [], "collections": {k: v.count() for k, v in collections.items()}}
    per_version = {v: {"r5": [], "r10": [], "mrr10": [], "context5": []} for v in collections}
    for key, question, target_ids in ([] if negative_only else QUESTIONS):
        row = {"key": key, "question": question, "target_page_ids": target_ids, "versions": {}}
        for version, collection in collections.items():
            r.collection = collection
            candidates = r.retrieve_multi_query(question)
            selected = r.rerank(question, candidates)
            ranked = r.diversify(candidates, 10)
            r5, _ = metrics(ranked[:5], target_ids)
            r10, mrr = metrics(ranked[:10], target_ids)
            context_coverage = len({str(x["metadata"].get("page_id")) for x in selected} & set(target_ids)) / len(target_ids)
            per_version[version]["r5"].append(r5)
            per_version[version]["r10"].append(r10)
            per_version[version]["mrr10"].append(mrr)
            per_version[version]["context5"].append(context_coverage)
            row["versions"][version] = {
                "candidate_count": len(candidates), "recall5": r5, "recall10": r10,
                "mrr10": mrr, "target_coverage_final5": context_coverage,
                "top10": [{"id": x["id"], "document": x["metadata"].get("document"),
                           "page_id": x["metadata"].get("page_id"),
                           "rrf_score": x.get("rrf_score"), "rerank_score": x.get("rerank_score")}
                          for x in ranked],
                "context5": [{"id": x["id"], "document": x["metadata"].get("document"),
                              "page_id": x["metadata"].get("page_id"),
                              "section_title": x["metadata"].get("section_title"),
                              "page": x["metadata"].get("page")}
                             for x in selected],
            }
        results["questions"].append(row)
        print("QUESTION", key, {v: row["versions"][v]["recall10"] for v in collections}, flush=True)

    for key, question in NEGATIVES:
        row = {"key": key, "question": question, "versions": {}}
        for version, collection in collections.items():
            r.collection = collection
            if not r.in_domain(question):
                row["versions"][version] = {"domain_gate": "rejected_before_retrieval", "top3": []}
                continue
            candidates = r.retrieve_multi_query(question)
            selected = r.rerank(question, candidates)
            row["versions"][version] = {
                "domain_gate": "retrieved_no_generation",
                "top3": [{"document": x["metadata"].get("document"), "page_id": x["metadata"].get("page_id"),
                          "rerank_score": x.get("rerank_score")} for x in selected[:3]],
            }
        results["negative_controls"].append(row)
        print("NEGATIVE", key, flush=True)
    results["summary"] = ({
        version: {metric: mean(values) for metric, values in metrics_map.items()}
        for version, metrics_map in per_version.items()
    } if not negative_only else {})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    output = OUT.with_name("wikipedia_expansion_v3_negative_controls.json") if negative_only else OUT
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results["summary"], ensure_ascii=False, indent=2))
    print("Saved", output)


if __name__ == "__main__":
    main()
