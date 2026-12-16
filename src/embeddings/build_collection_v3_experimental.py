"""Build a separate complete V3 collection by copying V1 and adding new vectors."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import chromadb
import numpy as np
from chromadb.config import Settings

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DB = ROOT / "databases/vector"
V3_DB = ROOT / "databases/vector_v3_experimental"
V1_NAME = "economic_history_e5_v1"
V2_NAME = "economic_history_e5_v2"
V3_NAME = "economic_history_e5_v3_experimental"
MANIFEST = ROOT / "data/processed/embeddings_v3/manifest.jsonl"
BATCH = 256


def load_embeddings_module():
    script = Path(__file__).with_name("generate_embeddings_v2.py")
    spec = importlib.util.spec_from_file_location("embeddings_base", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main() -> None:
    if V3_DB.exists():
        raise FileExistsError(f"V3 destination already exists; refusing to overwrite: {V3_DB}")
    source_client = chromadb.PersistentClient(
        path=str(SOURCE_DB), settings=Settings(anonymized_telemetry=False)
    )
    v1 = source_client.get_collection(V1_NAME, embedding_function=None)
    v2_count = source_client.get_collection(V2_NAME, embedding_function=None).count()
    if v1.count() != 14926 or v2_count != 15664:
        raise ValueError(f"Unexpected source counts: V1={v1.count()}, V2={v2_count}")

    V3_DB.mkdir(parents=True)
    client = chromadb.PersistentClient(
        path=str(V3_DB), settings=Settings(anonymized_telemetry=False)
    )
    target = client.create_collection(
        V3_NAME,
        metadata={"hnsw:space": "cosine", "model": "intfloat/multilingual-e5-small",
                  "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
                  "base_collection": V1_NAME, "expansion": "50 English Wikipedia articles"},
    )

    # Copy existing V1 records as returned by Chroma; no changes to source DB.
    copied = 0
    for offset in range(0, v1.count(), BATCH):
        page = v1.get(offset=offset, limit=BATCH,
                      include=["documents", "metadatas", "embeddings"])
        target.add(ids=page["ids"], documents=page["documents"],
                   metadatas=page["metadatas"], embeddings=np.asarray(page["embeddings"]).tolist())
        copied += len(page["ids"])
        print(f"Copied V1: {copied}/{v1.count()}", flush=True)

    base = load_embeddings_module()
    additions, ids = [], set()
    arrays = {}
    with MANIFEST.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            rid = row["id"]
            if rid in ids:
                raise ValueError(f"Duplicate new segment ID: {rid}")
            ids.add(rid)
            filename = row["vector_file"]
            if filename not in arrays:
                arrays[filename] = np.load(ROOT / "data/processed/embeddings_v3" / filename,
                                           allow_pickle=False)
            vector = arrays[filename][row["vector_row"]]
            if base.digest(vector.tobytes()) != row["vector_sha256"]:
                raise ValueError(f"Vector mismatch: {rid}")
            additions.append((rid, row["text"], base.chroma_metadata(row["metadata"]), vector))
            if len(additions) == BATCH:
                add_batch(target, additions)
                additions.clear()
    if additions:
        add_batch(target, additions)
    expected = v1.count() + len(ids)
    if target.count() != expected:
        raise ValueError(f"V3 count mismatch: {target.count()} != {expected}")
    if v1.count() != 14926 or source_client.get_collection(V2_NAME, embedding_function=None).count() != 15664:
        raise ValueError("An existing collection count changed")
    print(json.dumps({"collection": V3_NAME, "path": str(V3_DB), "base_v1_records": copied,
                      "new_segments": len(ids), "total_records": target.count(),
                      "v1_count_unchanged": v1.count(), "v2_count_unchanged": v2_count}, indent=2))


def add_batch(collection, rows):
    collection.add(ids=[r[0] for r in rows], documents=[r[1] for r in rows],
                   metadatas=[r[2] for r in rows], embeddings=[r[3].tolist() for r in rows])
    print(f"Added V3 records: {collection.count()}", flush=True)


if __name__ == "__main__":
    main()
