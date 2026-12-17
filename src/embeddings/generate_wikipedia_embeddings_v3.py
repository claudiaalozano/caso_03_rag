"""Generate and validate embeddings for only newly added Wikipedia passages."""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from itertools import zip_longest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE_SCRIPT = Path(__file__).with_name("generate_embeddings_v2.py")
INPUT = "wikipedia_chunks_v3_additions.jsonl"
OUTPUT = ROOT / "data/processed/embeddings_v3"


def load_base():
    spec = importlib.util.spec_from_file_location("embedding_pipeline_v2", BASE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main(input_file=INPUT, output=OUTPUT) -> None:
    base = load_base()
    base.FILES = {"wikipedia": input_file}
    base.OUT = output
    model = base.load_model()
    base.generate(model)

    manifest_path = output / "manifest.jsonl"
    ids, counts, documents = set(), Counter(), set()
    max_tokens = 0
    file_count = 0
    with manifest_path.open(encoding="utf-8") as saved_file:
        expected = base.records(model.tokenizer)
        for index, pair in enumerate(zip_longest(expected, map(json.loads, saved_file))):
            expected_row, saved = pair
            if expected_row is None or saved is None or expected_row != {k: v for k, v in saved.items() if k not in {
                "vector_file", "vector_row", "vector_sha256"
            }}:
                raise ValueError(f"Manifiesto no reproducible en la fila {index}")
            sid = saved["id"]
            if sid in ids:
                raise ValueError(f"ID duplicado: {sid}")
            ids.add(sid)
            metadata = saved["metadata"]
            base.verify_metadata(metadata)
            if saved["input_tokens"] > base.LIMIT or not saved["text"].strip():
                raise ValueError(f"Segmento vacío o fuera del límite: {sid}")
            counts[metadata["document_id"]] += 1
            documents.add(metadata["document_id"])
            max_tokens = max(max_tokens, saved["input_tokens"])
            shard, offset = divmod(index, base.SHARD)
            filename = f"vectors_{shard:04d}.npy"
            if saved["vector_file"] != filename or saved["vector_row"] != offset:
                raise ValueError(f"Correspondencia archivo/fila incorrecta: {sid}")
            if offset == 0:
                array = np.load(output / filename, allow_pickle=False)
                base.check_vectors(array, len(array))
                file_count += 1
            if base.digest(array[offset].tobytes()) != saved["vector_sha256"]:
                raise ValueError(f"Hash vectorial incorrecto: {sid}")
    if not ids:
        raise ValueError("No se generaron embeddings")
    summary = {
        "model": base.MODEL, "revision": base.REVISION, "dimension": base.DIM,
        "dtype": "float32", "normalized": True, "limit_tokens": base.LIMIT,
        "overlap_tokens": base.OVERLAP, "new_documents": len(documents),
        "new_chunks": sum(1 for _ in (ROOT / "data/processed/chunks" / input_file).open(encoding="utf-8")),
        "segments_embeddings": len(ids), "unique_ids": len(ids),
        "max_input_tokens": max_tokens, "shards": file_count,
        "segments_by_document_id": counts,
        "input_sha256": base.digest((ROOT / "data/processed/chunks" / input_file).read_bytes()),
        "manifest_sha256": base.digest(manifest_path.read_bytes()),
    }
    # Counter is not JSON serializable by default.
    summary["segments_by_document_id"] = dict(counts)
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
