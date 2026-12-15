"""Generación local E5 sin base vectorial. Ejecutar desde la raíz con
python src/embeddings/generate_embeddings_v2.py
"""

import hashlib
import json
import os
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"
OUT = DATA / "embeddings_v2"
FILES = {"pdf": "pdf_chunks.jsonl", "wikipedia": "wikipedia_chunks_v2.jsonl"}
MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
DIM = 384
LIMIT = 512
OVERLAP = 60
SHARD = 256


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_line(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"


def load_model():
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(torch.get_num_threads(), 6))
    model = SentenceTransformer(MODEL, revision=REVISION, local_files_only=True)
    if model.max_seq_length != LIMIT or model.get_embedding_dimension() != DIM:
        raise ValueError("Configuración del modelo inesperada")
    return model


def prefix(meta):
    start = f"passage: Source: {meta['source']}. "
    if meta["document_type"] == "pdf":
        return start + f"Document: {meta['document']}. Page: {meta['page']}. "
    path = " > ".join(meta["section_path"]) or meta["section_title"]
    section = f"Section: {path}. " if path else ""
    return start + f"Article: {meta['title']}. " + section


def segments(tokenizer, context, text):
    # Los offsets del tokenizador permiten conservar el original, sin decode.
    budget = LIMIT - len(tokenizer.encode(context)) - 16
    if budget <= OVERLAP or not text.strip():
        raise ValueError("Contexto excesivo o texto vacío")
    offsets = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                        verbose=False)["offset_mapping"]
    if not offsets:
        raise ValueError("Texto sin tokens")
    start = 0
    while True:
        end = min(start + budget, len(offsets))
        left = offsets[start][0] if start else 0
        right = len(text) if end == len(offsets) else offsets[end][0]
        part = text[left:right]
        length = len(tokenizer.encode(context + part, verbose=False))
        if not part.strip() or length > LIMIT:
            raise ValueError(f"Segmento inválido de {length} tokens")
        yield part, start, end, left, right, length
        if end == len(offsets):
            break
        start = end - OVERLAP


def records(tokenizer):
    seen = set()
    for kind, filename in FILES.items():
        with (DATA / "chunks" / filename).open(encoding="utf-8") as file:
            for line in file:
                meta = json.loads(line)
                text = meta.pop("text")
                meta["document_type"] = kind
                cid = meta["chunk_id"]
                if cid in seen:
                    raise ValueError(f"Chunk duplicado: {cid}")
                seen.add(cid)
                context = prefix(meta)
                for i, (part, start, end, left, right, length) in enumerate(
                    segments(tokenizer, context, text)
                ):
                    yield {
                        "id": f"{cid}_s{i}", "text": part, "prefix": context,
                        "metadata": {**meta, "original_chunk_id": cid, "segment_index": i},
                        "token_start": start, "token_end": end, "input_tokens": length,
                        "segment_char_start": left, "segment_char_end": right,
                    }


def check_vectors(array, count):
    if array.dtype != np.float32 or array.shape != (count, DIM) or not count:
        raise ValueError(f"Tipo o dimensiones incorrectos: {array.dtype} {array.shape}")
    norms = np.linalg.norm(array, axis=1)
    if not np.isfinite(array).all() or np.max(np.abs(norms - 1)) > 1e-5:
        raise ValueError("Vectores no finitos o sin normalizar")
    return norms


def generate(model):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(records(model.tokenizer))
    print(f"Segmentos: {len(rows)}", flush=True)
    pending = OUT / "manifest.jsonl.tmp"
    with pending.open("w", encoding="utf-8", newline="\n") as manifest:
        for first in range(0, len(rows), SHARD):
            batch = rows[first:first + SHARD]
            inputs = [r["prefix"] + r["text"] for r in batch]
            key = digest((REVISION + "".join(map(json_line, batch))).encode())
            path = OUT / f"vectors_{first // SHARD:04d}.npy"
            stamp = path.with_suffix(".sha256")
            if (path.exists() and stamp.exists()
                    and stamp.read_text() == key + " " + digest(path.read_bytes())):
                vectors = np.load(path, allow_pickle=False)
            else:
                vectors = model.encode(inputs, batch_size=12, normalize_embeddings=True,
                                       convert_to_numpy=True, show_progress_bar=False)
                check_vectors(vectors, len(batch))
                np.save(path, vectors, allow_pickle=False)
                stamp.write_text(key + " " + digest(path.read_bytes()), encoding="ascii")
            check_vectors(vectors, len(batch))
            for j, row in enumerate(batch):
                row.update(vector_file=path.name, vector_row=j,
                           vector_sha256=digest(vectors[j].tobytes()))
                manifest.write(json_line(row))
            manifest.flush()
            print(f"{first + len(batch)}/{len(rows)}", flush=True)
    pending.replace(OUT / "manifest.jsonl")


def chroma_metadata(meta):
    """Proyección escalar para el paso posterior. El manifiesto conserva los nulos."""
    return {
        key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
        for key, value in meta.items() if value is not None
    }


def verify_metadata(meta):
    for key in ("chunk_id", "document", "document_path", "source", "document_id"):
        if not meta[key]:
            raise ValueError(f"Falta {key}")
    if meta["document_type"] == "pdf":
        page = meta["page"]
        if type(page) is not int or page < 1 or page != meta["page_start"] or page != meta["page_end"]:
            raise ValueError("Página PDF incorrecta")
    else:
        for source in [meta, *meta["additional_sources"]]:
            if source["page"] is not None or not all(
                source[key] for key in ("section_id", "page_id", "revision_id", "permanent_url")
            ):
                raise ValueError("Referencia de Wikipedia incorrecta")
            if not isinstance(source["section_path"], list) or source["section_index"] < 0:
                raise ValueError("Sección incorrecta")
    if any(type(v) not in (str, int, float, bool) for v in chroma_metadata(meta).values()):
        raise ValueError("Metadatos no escalares")


def validate(tokenizer):
    """Repite la segmentación y comprueba la correspondencia con los archivos en disco."""
    manifest = OUT / "manifest.jsonl"
    ids = set()
    chunks = defaultdict(set)
    docs = defaultdict(set)
    totals = Counter()
    min_norm, max_norm, longest = 2., 0., 0
    files = []
    with manifest.open(encoding="utf-8") as file:
        pairs = zip_longest(records(tokenizer), map(json.loads, file))
        for index, (expected, saved) in enumerate(pairs):
            if expected is None or saved is None or any(saved[k] != v for k, v in expected.items()):
                raise ValueError(f"Manifiesto inconsistente en la fila {index}")
            sid = saved["id"]
            if sid in ids:
                raise ValueError(f"ID de segmento repetido: {sid}")
            ids.add(sid)
            meta = saved["metadata"]
            verify_metadata(meta)
            kind = meta["document_type"]
            chunks[kind].add(meta["chunk_id"])
            docs[kind].add(meta["document_id"])
            totals[kind] += 1
            longest = max(longest, saved["input_tokens"])
            shard, offset = divmod(index, SHARD)
            filename = f"vectors_{shard:04d}.npy"
            if saved["vector_file"] != filename or saved["vector_row"] != offset:
                raise ValueError(f"Referencia incorrecta: {sid}")
            if offset == 0:
                files.append(filename)
                array = np.load(OUT / filename, allow_pickle=False)
                norms = check_vectors(array, len(array))
                min_norm = min(min_norm, float(norms.min()))
                max_norm = max(max_norm, float(norms.max()))
            if digest(array[offset].tobytes()) != saved["vector_sha256"]:
                raise ValueError(f"Vector incorrecto: {sid}")
    counts = {k: len(v) for k, v in chunks.items()}
    documents = {k: len(v) for k, v in docs.items()}
    if counts != {"pdf": 6399, "wikipedia": 3165} or documents != {"pdf": 38, "wikipedia": 100}:
        raise ValueError(f"Corpus inesperado: {counts}, {documents}")
    if len(array) != offset + 1 or set(files) != {p.name for p in OUT.glob("vectors_*.npy")}:
        raise ValueError("Vectores adicionales sin registro")
    summary = {
        "model": MODEL, "revision": REVISION, "dimension": DIM, "dtype": "float32",
        "normalized": True, "min_norm": min_norm, "max_norm": max_norm,
        "max_input_tokens": longest, "limit": LIMIT, "overlap_tokens": OVERLAP,
        "documents": documents, "chunks": counts, "segments": dict(totals),
        "embeddings": len(ids), "unique_ids": len(ids), "shards": len(files),
        "manifest_sha256": digest(manifest.read_bytes()),
        "input_sha256": {name: digest((DATA / "chunks" / name).read_bytes())
                         for name in FILES.values()},
    }
    report = json.dumps(summary, indent=2)
    (OUT / "summary.json").write_text(report + "\n", encoding="utf-8")
    print(report)
    return summary


if __name__ == "__main__":
    model = load_model()
    generate(model)
    validate(model.tokenizer)
