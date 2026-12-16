"""Copy experimental V3 into a separate V4 store and append validated additions."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import chromadb
import numpy as np
from chromadb.config import Settings

ROOT = Path(__file__).resolve().parents[2]
V1_DB = ROOT / "databases/vector"
V3_DB = ROOT / "databases/vector_v3_experimental"
V4_DB = ROOT / "databases/vector_v4_experimental"
V1_NAME = "economic_history_e5_v1"
V2_NAME = "economic_history_e5_v2"
V3_NAME = "economic_history_e5_v3_experimental"
V4_NAME = "economic_history_e5_v4_experimental"
MANIFEST = ROOT / "data/processed/embeddings_v4/manifest.jsonl"
BATCH = 256


def load_embeddings_module():
    script = Path(__file__).with_name("generate_embeddings_v2.py")
    spec = importlib.util.spec_from_file_location("embeddings_base_v4", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main() -> None:
    if V4_DB.exists():
        raise FileExistsError(f"V4 destination already exists; refusing to overwrite: {V4_DB}")
    base_client = chromadb.PersistentClient(path=str(V1_DB), settings=Settings(anonymized_telemetry=False))
    v1 = base_client.get_collection(V1_NAME, embedding_function=None)
    v2_count = base_client.get_collection(V2_NAME, embedding_function=None).count()
    v3_client = chromadb.PersistentClient(path=str(V3_DB), settings=Settings(anonymized_telemetry=False))
    v3 = v3_client.get_collection(V3_NAME, embedding_function=None)
    v1_before, v2_before, v3_before = v1.count(), v2_count, v3.count()
    if (v1_before, v2_before, v3_before) != (14926, 15664, 16714):
        raise ValueError(f"Unexpected source counts: V1={v1_before}, V2={v2_before}, V3={v3_before}")

    V4_DB.mkdir(parents=True)
    target_client = chromadb.PersistentClient(path=str(V4_DB), settings=Settings(anonymized_telemetry=False))
    target = target_client.create_collection(
        V4_NAME,
        metadata={"hnsw:space": "cosine", "model": "intfloat/multilingual-e5-small",
                  "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
                  "base_collection": V3_NAME, "expansion": "12 historical-context Wikipedia articles"},
    )
    copied = 0
    for offset in range(0, v3_before, BATCH):
        batch = v3.get(offset=offset, limit=BATCH, include=["documents", "metadatas", "embeddings"])
        target.add(ids=batch["ids"], documents=batch["documents"], metadatas=batch["metadatas"],
                   embeddings=np.asarray(batch["embeddings"]).tolist())
        copied += len(batch["ids"])
        print(f"Copied V3: {copied}/{v3_before}", flush=True)

    base = load_embeddings_module()
    arrays = {}
    additions = []
    new_ids = set()
    new_segments = 0
    with MANIFEST.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            sid = row["id"]
            if sid in new_ids:
                raise ValueError(f"Duplicate new segment ID: {sid}")
            new_ids.add(sid)
            name = row["vector_file"]
            if name not in arrays:
                arrays[name] = np.load(ROOT / "data/processed/embeddings_v4" / name, allow_pickle=False)
            vector = arrays[name][row["vector_row"]]
            if base.digest(vector.tobytes()) != row["vector_sha256"]:
                raise ValueError(f"Vector mismatch: {sid}")
            additions.append((sid, row["text"], base.chroma_metadata(row["metadata"]), vector))
            if len(additions) == BATCH:
                add_batch(target, additions)
                new_segments += len(additions)
                additions.clear()
    if additions:
        add_batch(target, additions)
        new_segments += len(additions)
    expected = v3_before + len(new_ids)
    if target.count() != expected:
        raise ValueError(f"V4 count mismatch: {target.count()} != {expected}")
    if (v1.count(), base_client.get_collection(V2_NAME, embedding_function=None).count(), v3.count()) != (v1_before, v2_before, v3_before):
        raise ValueError("An existing collection count changed during V4 build")
    report = {"collection": V4_NAME, "path": str(V4_DB), "base_v3_records_copied": copied,
              "new_segments_added": new_segments, "new_unique_ids": len(new_ids),
              "total_records": target.count(), "v1_v2_v3_counts_unchanged": True}
    (ROOT / "data/processed/embeddings_v4/collection_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


def add_batch(collection, rows):
    collection.add(ids=[r[0] for r in rows], documents=[r[1] for r in rows],
                   metadatas=[r[2] for r in rows], embeddings=[r[3].tolist() for r in rows])
    print(f"V4 records: {collection.count()}", flush=True)


if __name__ == "__main__":
    main()
