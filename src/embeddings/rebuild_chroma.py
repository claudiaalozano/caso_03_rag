"""Reconstrucción independiente desde los archivos E5. Nunca abre otra base."""
import argparse
import json
import re
from itertools import islice

import numpy as np

from . import generate_embeddings_v2 as e5


INPUTS = {
    'embeddings_v2': tuple(e5.FILES.values()),
    'embeddings_v3': ('wikipedia_chunks_v3_additions.jsonl',),
    'embeddings_v4': ('wikipedia_chunks_v4_additions.jsonl',),
}


def destination(name):
    if not re.fullmatch('[a-z][a-z0-9_]{0,30}', name):
        raise ValueError('Usa un nombre corto en minúsculas, sin rutas.')
    return e5.ROOT / 'databases' / ('vector_clean_' + name), 'economic_history_e5_clean_' + name


def records(inputs=None):
    seen = set()
    for folder, files in (INPUTS if inputs is None else inputs).items():
        path = e5.DATA / folder
        summary = json.loads((path / 'summary.json').read_text(encoding='utf-8'))
        if (summary['model'], summary['revision'], summary['dimension'], summary['normalized']) != (
                e5.MODEL, e5.REVISION, e5.DIM, True):
            raise ValueError(f'Modelo incompatible en {folder}')
        hashes = summary['input_sha256']
        for filename in files:
            expected = hashes[filename] if isinstance(hashes, dict) else hashes
            if e5.digest((e5.DATA / 'chunks' / filename).read_bytes()) != expected:
                raise ValueError(f'Los chunks han cambiado. Regenera los embeddings de {filename}.')
        manifest = path / 'manifest.jsonl'
        if e5.digest(manifest.read_bytes()) != summary['manifest_sha256']:
            raise ValueError(f'Manifiesto alterado en {folder}')
        count = 0
        with manifest.open(encoding='utf-8') as stream:
            for row in map(json.loads, stream):
                sid = row['id']
                if not sid or sid in seen or not row['text'].strip():
                    raise ValueError(f'Segmento vacío o duplicado en {folder}: {sid}')
                seen.add(sid)
                meta = row['metadata']
                e5.verify_metadata(meta)
                if (sid != f"{meta['chunk_id']}_s{meta['segment_index']}"
                        or row['prefix'] != e5.prefix(meta) or not 0 < row['input_tokens'] <= e5.LIMIT):
                    raise ValueError(f'Identificador, contexto o longitud incorrectos para {sid}')
                shard, offset = divmod(count, e5.SHARD)
                file = f'vectors_{shard:04d}.npy'
                if row['vector_file'] != file or row['vector_row'] != offset:
                    raise ValueError(f'Posición incorrecta de {sid}')
                if offset == 0:
                    array = np.load(path / file, allow_pickle=False)
                    e5.check_vectors(array, len(array))
                vector = array[offset]
                if e5.digest(vector.tobytes()) != row['vector_sha256']:
                    raise ValueError(f'Vector incorrecto para {sid}')
                count += 1
                yield sid, row['text'], e5.chroma_metadata(row['metadata']), vector
        if not count or count != summary['unique_ids']:
            raise ValueError(f'Número de registros incorrecto en {folder}')
        print(folder, count, flush=True)


def build(name, inputs=None, record_source=None):
    import chromadb
    from chromadb.config import Settings

    path, collection = destination(name)
    path.mkdir(exist_ok=False)
    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    target = client.create_collection(collection, embedding_function=None,
        metadata={'hnsw:space': 'cosine', 'model': e5.MODEL, 'revision': e5.REVISION})
    stream = records(inputs) if record_source is None else record_source()
    count = 0
    while batch := list(islice(stream, e5.SHARD)):
        ids, texts, metadata, vectors = zip(*batch)
        target.add(ids=list(ids), documents=list(texts), metadatas=list(metadata),
                   embeddings=np.stack(vectors))
        stored = target.get(ids=list(ids), include=['documents', 'metadatas', 'embeddings'])
        positions = {sid: i for i, sid in enumerate(stored['ids'])}
        for sid, text, meta, vector in batch:
            i = positions[sid]
            if (stored['documents'][i] != text or stored['metadatas'][i] != meta
                    or not np.allclose(stored['embeddings'][i], vector, rtol=0, atol=1e-6)):
                raise ValueError(f'Error de lectura tras indexar {sid}')
        count += len(batch)
        print(f'{count} segmentos insertados', flush=True)
    if count != target.count():
        raise ValueError('Carga incompleta')
    (path / 'ready.json').write_text(json.dumps(dict(collection=collection, count=count,
        model=e5.MODEL, revision=e5.REVISION)), encoding='utf-8')
    print(collection, count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--create', metavar='NOMBRE')
    args = parser.parse_args()
    if args.check:
        print('Segmentos validados:', sum(1 for _ in records()))
    else:
        build(args.create)


if __name__ == '__main__':
    main()
