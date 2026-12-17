"""Compara el recuperador documental de producción sin inicializar el generador."""
import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/evaluation/v1_vs_v2"
QUESTIONS = [
    "¿Cuáles fueron las causas de la Gran Depresión de 1929?",
    "¿Qué fue Bretton Woods y cuáles fueron sus principales objetivos?",
    "¿Qué provocó el final del sistema de Bretton Woods?",
    "¿Qué factores explicaron el crecimiento económico alemán en 2015?",
    "¿Cuáles fueron las causas de la inflación argentina de 2022?",
    "¿Qué provocó la crisis del petróleo de 1973?",
    "¿Cuáles fueron las consecuencias económicas de la crisis del petróleo de 1973?",
    "¿Qué factores explicaron la contracción del PIB español en 2020?",
    "¿Cuáles fueron las causas de la crisis financiera de 2008?",
    "¿Cuáles fueron las consecuencias económicas del Tratado de Maastricht?",
    "¿Cómo influyeron los tipos de interés en la crisis de deuda de América Latina en los años ochenta?",
    "¿Cómo afectó la hiperinflación a Alemania en 1923?",
    "¿Qué papel desempeñó el Plan Marshall en la recuperación de Europa occidental?",
    "¿Qué provocó la crisis financiera asiática de 1997?",
    "¿Por qué sufrió Rusia una crisis financiera en 1998?",
    "¿Cómo cambió la economía de China con las reformas iniciadas en 1978?",
    "¿Qué impulsó el crecimiento económico de Japón después de la Segunda Guerra Mundial?",
    "¿Qué relación tuvo el pánico bancario de 1907 con la creación de la Reserva Federal?",
    "¿Qué efectos tuvo la introducción del euro en el comercio entre sus miembros?",
    "¿Cómo afectó la pandemia al comercio internacional en 2020?",
]


def production():
    # El subproceso también ejecuta este archivo directamente desde evaluation/.
    econ_spec = importlib.util.spec_from_file_location('consultas_economicas', ROOT / 'src/consultas_economicas.py')
    econ = importlib.util.module_from_spec(econ_spec)
    econ_spec.loader.exec_module(econ)
    # Cargar las definiciones originales, omitiendo los efectos de importar el módulo
    # (clientes de Claude y Chroma, variables de entorno y capa de consultas SQL).
    spec = importlib.util.spec_from_file_location('hybrid', ROOT / 'src/hybrid.py')
    hybrid = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hybrid)
    env = dict(re=re, unicodedata=unicodedata, lru_cache=lru_cache, DEBUG=False, hybrid=hybrid,
               texto_economico=econ.texto_economico)
    for filename in ("consultas_un_accounts.py", "rag_documental.py"):
        path = ROOT / "src" / filename
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key == "COUNTRIES_ES" or (filename == "rag_documental.py" and key.isupper()):
                    try:
                        env[key] = ast.literal_eval(node.value)
                    except (ValueError, TypeError):
                        pass
            if filename == "rag_documental.py" and isinstance(node, ast.FunctionDef):
                exec(compile(ast.Module([node], []), str(path), "exec"), env)
                if node.name == "build_context":
                    break
    return env


def trial(env, question):
    import numpy as np

    candidates = env["retrieve_multi_query"](question)
    selected = env["rerank"](question, candidates)
    context = env["build_context"](selected)
    # Extender el orden ya puntuado hasta 10 con el mismo límite por documento.
    ranked = sorted(candidates, key=lambda x: -x["total_score"])
    top, counts = [], {}
    for item in ranked:
        m = item["metadata"]
        key = m.get("document_path") or m["document"]
        if counts.get(key, 0) < env["MAX_PER_DOCUMENT"]:
            top.append(item)
            counts[key] = counts.get(key, 0) + 1
        if len(top) == 10:
            break
    if top[:5] != selected or len(selected) != 5:
        raise ValueError("Selección distinta de la de producción")
    queries = list(dict.fromkeys([question, env["english_query"](question)]))
    # El 1.0 de un candidato exclusivamente léxico es un marcador, no una distancia.
    lexical = [r for r in top if 'vector' not in r['ranks']]
    if lexical:
        q = env["embedding_model"].encode(["query: " + s for s in queries], normalize_embeddings=True)
        got = env["collection"].get(ids=[r["id"] for r in lexical], include=["embeddings"])
        for r in lexical:
            v = got["embeddings"][got["ids"].index(r["id"])]
            r["cosine_posthoc"] = float(1 - max(q @ v / np.linalg.norm(v)))
    return dict(question=question, queries=queries, countries=sorted(env["detect_target_countries"](question)),
                dedicated=[], context=context,
                top=[r["id"] for r in top], candidates=ranked)


def run(db_dir):
    os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    import torch
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import CrossEncoder, SentenceTransformer

    torch.set_num_threads(min(6, torch.get_num_threads()))
    env = production()
    env["embedding_model"] = SentenceTransformer(env["EMBEDDING_MODEL"], local_files_only=True)
    env["reranker"] = CrossEncoder(env["RERANKER_MODEL"], max_length=512, local_files_only=True)
    client = chromadb.PersistentClient(path=db_dir, settings=Settings(anonymized_telemetry=False))
    for version, count in (("v1", 14926), ("v2", 15664)):
        collection = client.get_collection("economic_history_e5_" + version, embedding_function=None)
        if collection.count() != count:
            raise ValueError(collection.name)
        env["collection"] = collection
        with (OUT / f"{version}.jsonl").open("w", encoding="utf-8") as file:
            for i, question in enumerate(QUESTIONS, 1):
                result = trial(env, question)
                file.write(json.dumps(result, ensure_ascii=False) + "\n")
                file.flush()
                print(version, i, len(result["candidates"]), flush=True)


def compare():
    OUT.mkdir(parents=True, exist_ok=True)
    # El subproceso libera los archivos de Chroma antes de retirar la copia.
    with tempfile.TemporaryDirectory() as temp:
        db = shutil.copytree(ROOT / "databases/vector", Path(temp) / "snapshot")
        subprocess.run([sys.executable, "-B", __file__, "--snapshot", str(db)], check=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--snapshot"]:
        run(sys.argv[2])
    else:
        if "--report-only" not in sys.argv:
            compare()
        from comparison_report import report
        report(OUT, QUESTIONS, production())
