"""Prueba local y aislada de embeddings Qwen3 para cuatro fuentes existentes."""
import json
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer

from src.embeddings import generate_embeddings_v2 as base

MODEL = 'Qwen/Qwen3-Embedding-0.6B'
OUT = base.DATA / 'piloto_qwen3'


def main():
    rows = []
    for folder in ('embeddings_v2', 'embeddings_v3', 'embeddings_v4', 'embeddings_historia'):
        path = base.DATA / folder / 'manifest.jsonl'
        if not path.is_file():
            raise FileNotFoundError(f'Falta {path}')
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                if row.get('text', '').strip():
                    rows.append(row)
                    break
            else:
                raise ValueError(f'El manifiesto está vacío: {path}')
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Los identificadores de muestra no son únicos')
    snapshot = Path(snapshot_download(MODEL, local_files_only=True))
    print('Cargando Qwen3 en CPU. Puede tardar varios minutos.', flush=True)
    model = SentenceTransformer(str(snapshot), device='cpu', local_files_only=True,
                                model_kwargs={'dtype': torch.float32})
    if model.get_embedding_dimension() != 1024:
        raise ValueError('Dimensión inesperada')
    inputs = [r['prefix'].removeprefix('passage: ') + r['text'] for r in rows]
    lengths = [len(model.tokenizer.encode(x, add_special_tokens=True)) for x in inputs]
    if max(lengths) > model.max_seq_length:
        raise ValueError('Una muestra supera el límite del modelo')
    print('Generando cuatro vectores de prueba…', flush=True)
    vectors = np.asarray(model.encode(inputs, batch_size=1, normalize_embeddings=True,
                                      show_progress_bar=False), dtype=np.float32)
    if vectors.shape != (4, 1024):
        raise ValueError(f'Dimensiones incorrectas: {vectors.shape}')
    if not np.isfinite(vectors).all():
        raise ValueError('Los vectores contienen valores NaN o infinitos')
    norms = np.linalg.norm(vectors, axis=1)
    if np.any(norms == 0):
        raise ValueError('Hay un vector vacío')
    vectors /= norms[:, None]
    norms = np.linalg.norm(vectors, axis=1)
    if not np.allclose(norms, 1, atol=1e-5):
        raise ValueError(f'Normalización incorrecta: {norms}')
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / 'vectores.npy', vectors, allow_pickle=False)
    result = {'model': MODEL, 'revision': snapshot.name, 'dimension': 1024,
              'count': len(rows), 'normalized': True,
              'records': [{'id': r['id'], 'document': r['metadata']['document'],
                           'tokens': n} for r, n in zip(rows, lengths, strict=True)]}
    (OUT / 'manifiesto.json').write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                         encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    print('Prueba completada. No se ha modificado ChromaDB.', flush=True)


if __name__ == '__main__':
    main()
