"""Importa los lotes E5 validados. Nunca actualiza ni borra registros existentes."""
import json
from collections import Counter

import chromadb
import numpy as np
from chromadb.config import Settings
from chromadb.errors import NotFoundError

if __package__:
    from . import generate_embeddings_v2 as e5
else:
    import generate_embeddings_v2 as e5

DB = e5.ROOT / "databases/vector"
NAME = "economic_history_e5_v2"
EXPECTED = {"pdf": 11483, "wikipedia": 4181}
TOTAL = sum(EXPECTED.values())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def metadata(meta):
    e5.verify_metadata(meta)
    result = e5.chroma_metadata(meta)
    result["original_chunk_id"] = meta["chunk_id"]
    if meta["document_type"] == "wikipedia":
        result["article_url"] = meta["url"]
        result["url"] = meta["permanent_url"]
    return result


def load_records():
    summary = json.loads((e5.OUT / "summary.json").read_bytes())
    require(summary["model"] == e5.MODEL and summary["revision"] == e5.REVISION
            and summary["dimension"] == e5.DIM and summary["segments"] == EXPECTED
            and summary["embeddings"] == TOTAL, "Resumen incompatible")
    for name in e5.FILES.values():
        require(e5.digest((e5.DATA / "chunks" / name).read_bytes()) == summary["input_sha256"][name],
                f"SHA-256 de entrada incorrecto: {name}")
    raw = (e5.OUT / "manifest.jsonl").read_bytes()
    require(e5.digest(raw) == summary["manifest_sha256"], "SHA-256 del manifiesto incorrecto")
    rows = [json.loads(line) for line in raw.splitlines()]
    require(len(rows) == TOTAL, "Manifiesto incompleto")
    records = {}
    counts = Counter()
    for start in range(0, TOTAL, e5.SHARD):
        batch = rows[start:start + e5.SHARD]
        path = e5.OUT / f"vectors_{start // e5.SHARD:04d}.npy"
        vectors = np.load(path, allow_pickle=False)
        e5.check_vectors(vectors, len(batch))
        originals = []
        for i, row in enumerate(batch):
            sid = row["id"]
            meta = row["metadata"]
            require(row.pop("vector_file") == path.name and row.pop("vector_row") == i,
                    f"Referencia vectorial incorrecta: {sid}")
            require(row.pop("vector_sha256") == e5.digest(vectors[i].tobytes()),
                    f"SHA-256 del vector incorrecto: {sid}")
            originals.append(e5.json_line(row))
            require(sid not in records and sid == f"{meta['chunk_id']}_s{meta['segment_index']}"
                    and meta["original_chunk_id"] == meta["chunk_id"], f"ID incorrecto: {sid}")
            require(row["text"].strip() and row["prefix"] == e5.prefix(meta), f"Texto inválido: {sid}")
            records[sid] = (row["text"], metadata(meta), vectors[i])
            counts[meta["document_type"]] += 1
        key = e5.digest((e5.REVISION + "".join(originals)).encode())
        require(path.with_suffix(".sha256").read_text().split() == [key, e5.digest(path.read_bytes())],
                f"Huella de lote incorrecta: {path.name}")
    require(counts == EXPECTED, f"Distribución inesperada: {counts}")
    print("Validación previa completada:", counts, flush=True)
    return records


def client():
    require((DB / "chroma.sqlite3").is_file(), "No se encuentra la base persistente")
    return chromadb.PersistentClient(path=str(DB), settings=Settings(anonymized_telemetry=False))


def collection_v2(db, create=False):
    try:
        collection = db.get_collection(NAME, embedding_function=None)
    except NotFoundError:
        if not create:
            raise
        collection = db.create_collection(
            NAME, embedding_function=None, configuration={"hnsw": {"space": "cosine"}},
            metadata={"model": e5.MODEL, "revision": e5.REVISION},
        )
    require(collection.configuration["hnsw"]["space"] == "cosine", "V2 no usa coseno")
    config = collection.metadata or {}
    require(config.get("model", e5.MODEL) == e5.MODEL and
            config.get("revision", e5.REVISION) == e5.REVISION, "Modelo V2 incompatible")
    return collection


def inspect(collection, records):
    """Compara por ID, sin depender del orden devuelto por Chroma."""
    seen = set()
    sources = Counter()
    count = collection.count()
    for offset in range(0, count, e5.SHARD):
        result = collection.get(offset=offset, limit=e5.SHARD,
                                include=["embeddings", "documents", "metadatas"])
        for i, sid in enumerate(result["ids"]):
            require(sid in records and sid not in seen, f"ID ajeno o repetido en V2: {sid}")
            text, meta, vector = records[sid]
            actual = result["metadatas"][i]
            require(text == result["documents"][i], f"Conflicto de texto: {sid}")
            require(meta == actual and all(type(v) is type(actual[k]) for k, v in meta.items()),
                    f"Conflicto de metadatos: {sid}")
            stored = result["embeddings"][i]
            # HNSW puede renormalizar los vectores para coseno.
            require(stored.shape == (e5.DIM,) and np.allclose(stored, vector, rtol=0, atol=1e-6),
                    f"Conflicto de vector: {sid}")
            seen.add(sid)
            sources[actual["source"]] += 1
    require(len(seen) == count, "Lectura incompleta de V2")
    print("V2:", len(seen), dict(sources), flush=True)
    return seen


def main():
    records = load_records()
    db = client()
    collection = collection_v2(db, create=True)
    seen = inspect(collection, records)
    missing = [sid for sid in records if sid not in seen]
    for start in range(0, len(missing), e5.SHARD):
        ids = missing[start:start + e5.SHARD]
        texts, metas, vectors = zip(*(records[sid] for sid in ids))
        collection.add(ids=ids, documents=list(texts), metadatas=list(metas),
                       embeddings=np.stack(vectors))
    print("Añadidos:", len(missing), flush=True)
    if missing:
        seen = inspect(collection, records)
    require(seen == records.keys() and collection.count() == TOTAL, "V2 incompleta")


if __name__ == "__main__":
    main()
