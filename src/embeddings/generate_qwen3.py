"""Genera vectores Qwen3 en lotes, sin abrir ni modificar ChromaDB."""
import argparse
import json
import re
from pathlib import Path

import numpy as np

from src.embeddings import generate_embeddings_v2 as base
from src.embeddings import rebuild_chroma
from src.ingestion import ampliar_historia as historia

MODEL = 'Qwen/Qwen3-Embedding-0.6B'
OUT = base.DATA / 'embeddings_qwen3'
INPUTS = {**rebuild_chroma.INPUTS, historia.VECTORS: (historia.ADDITIONS,)}
BATCH = 16


def input_records():
    processed = historia.read(historia.WORK / 'procesado.json')
    if processed != dict(index=historia.verify_files(), chunks=historia.signature(
            (base.DATA / 'chunks' / historia.ADDITIONS).read_bytes())):
        raise ValueError('La ampliación ha cambiado. Repite el paso procesar.')
    seen = set()
    for folder, files in INPUTS.items():
        root = base.DATA / folder
        summary = json.loads((root / 'summary.json').read_text(encoding='utf-8'))
        manifest = root / 'manifest.jsonl'
        if base.digest(manifest.read_bytes()) != summary['manifest_sha256']:
            raise ValueError(f'Manifiesto alterado: {manifest}')
        hashes = summary['input_sha256']
        for name in files:
            expected = hashes[name] if isinstance(hashes, dict) else hashes
            if base.digest((base.DATA / 'chunks' / name).read_bytes()) != expected:
                raise ValueError(f'Los chunks no coinciden con {folder}: {name}')
        count = 0
        with manifest.open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                sid = row['id']
                if not sid or sid in seen or not row['text'].strip():
                    raise ValueError(f'ID duplicado o texto vacío: {sid}')
                base.verify_metadata(row['metadata'])
                seen.add(sid)
                count += 1
                yield row
        if count != summary['unique_ids']:
            raise ValueError(f'Recuento incorrecto en {folder}')
        print(f'{folder}: {count} segmentos', flush=True)


def generate(rows, device='cpu'):
    import torch
    from huggingface_hub import snapshot_download
    from sentence_transformers import SentenceTransformer

    if device == 'cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA no está disponible en este entorno de PyTorch')
    snapshot = Path(snapshot_download(MODEL, local_files_only=True))
    torch.set_num_threads(min(6, torch.get_num_threads()))
    print(f'Cargando Qwen3 en {device.upper()}…', flush=True)
    model = SentenceTransformer(str(snapshot), device=device, local_files_only=True,
                                model_kwargs={'dtype': torch.float32})
    if model.get_embedding_dimension() != 1024:
        raise ValueError('Dimensión inesperada')
    OUT.mkdir(parents=True, exist_ok=True)
    pending = OUT / 'manifest.jsonl.tmp'
    with pending.open('w', encoding='utf-8', newline='\n') as manifest:
        for first in range(0, len(rows), BATCH):
            batch = rows[first:first+BATCH]
            inputs = [r['prefix'].removeprefix('passage: ') + r['text'] for r in batch]
            lengths = [len(model.tokenizer.encode(x, add_special_tokens=True)) for x in inputs]
            if max(lengths) > model.max_seq_length:
                raise ValueError(f'Entrada demasiado larga en el lote {first // BATCH}')
            key = base.digest((MODEL + snapshot.name + '\n'.join(
                base.json_line(r) for r in batch)).encode('utf-8'))
            path = OUT / f'vectors_{first // BATCH:05d}.npy'
            stamp = path.with_suffix('.sha256')
            if path.exists() and stamp.exists() and stamp.read_text(encoding='ascii') == (
                    key + ' ' + base.digest(path.read_bytes())):
                vectors = np.load(path, allow_pickle=False)
            else:
                vectors = np.asarray(model.encode(inputs, batch_size=1,
                    normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)
                if vectors.shape != (len(batch), 1024) or not np.isfinite(vectors).all():
                    raise ValueError(f'Vectores inválidos en {first}')
                norms = np.linalg.norm(vectors, axis=1)
                if np.any(norms == 0):
                    raise ValueError(f'Vector vacío en {first}')
                vectors /= norms[:, None]
                temp = path.with_suffix('.tmp')
                with temp.open('wb') as file:
                    np.save(file, vectors, allow_pickle=False)
                temp.replace(path)
                stamp.write_text(key + ' ' + base.digest(path.read_bytes()), encoding='ascii')
            if (vectors.dtype != np.float32 or vectors.shape != (len(batch), 1024)
                    or not np.isfinite(vectors).all() or not np.allclose(
                        np.linalg.norm(vectors, axis=1), 1, atol=1e-5)):
                raise ValueError(f'Lote inválido: {path}')
            for i, (row, tokens) in enumerate(zip(batch, lengths, strict=True)):
                record = {'id': row['id'], 'text': row['text'], 'metadata': row['metadata'],
                          'input_text': inputs[i], 'input_tokens': tokens,
                          'vector_file': path.name, 'vector_row': i,
                          'vector_sha256': base.digest(vectors[i].tobytes())}
                manifest.write(base.json_line(record))
            manifest.flush()
            print(f'{first + len(batch)}/{len(rows)} segmentos', flush=True)
    pending.replace(OUT / 'manifest.jsonl')
    summary = {'model': MODEL, 'revision': snapshot.name, 'dimension': 1024, 'device': device,
               'normalized': True, 'count': len(rows), 'batch_size': BATCH,
               'manifest_sha256': base.digest((OUT / 'manifest.jsonl').read_bytes())}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('Generación completada:', json.dumps(summary), flush=True)


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generar', action='store_true', help='Genera vectores')
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
    parser.add_argument('--salida', default='embeddings_qwen3',
                        help='Nombre de carpeta dentro de data/processed')
    args = parser.parse_args()
    if not re.fullmatch(r'embeddings_qwen3(?:_[a-z0-9_]+)?', args.salida):
        parser.error('Usa embeddings_qwen3 o un sufijo con letras minúsculas, números y guiones bajos')
    if args.dispositivo == 'cuda' and args.salida == 'embeddings_qwen3':
        parser.error('Usa una salida independiente para CUDA, por ejemplo --salida embeddings_qwen3_gpu')
    OUT = base.DATA / args.salida
    print('Comprobando entradas y metadatos…', flush=True)
    rows = list(input_records())
    print(f'Total de segmentos únicos: {len(rows)}', flush=True)
    if args.generar:
        generate(rows, device=args.dispositivo)
    else:
        print('Comprobación completada. No se han generado vectores.', flush=True)


if __name__ == '__main__':
    main()
