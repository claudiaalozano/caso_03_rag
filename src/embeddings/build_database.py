"""Crea una base Chroma nueva desde chunks, sin archivos externos de embeddings."""
import argparse
import hashlib
import json
import os
from collections import Counter
from itertools import islice
from pathlib import Path

import numpy as np

from src.config import (ROOT, EMBEDDING_MODEL, EMBEDDING_REVISION, EMBEDDING_DIMENSION,
                        EMBEDDING_LIMIT, EMBEDDING_OVERLAP, destination)


DEFAULT_CHUNKS = (
    'data/processed/chunks/pdf_chunks.jsonl',
    'data/processed/chunks/wikipedia_chunks_v2.jsonl',
    'data/processed/chunks/wikipedia_chunks_v3_additions.jsonl',
    'data/processed/chunks/wikipedia_chunks_v4_additions.jsonl',
    'data/processed/chunks/wikipedia_historia_adiciones.jsonl',
    'data/experiments/fuentes_catalogo/chunks/documentos.jsonl',
)


def default_paths():
    structured = ROOT / 'data/processed/chunks/structured_documents.jsonl'
    if structured.exists():
        summary = json.loads(structured.with_suffix('.summary.json').read_text(encoding='utf-8'))
        if not summary.get('complete') or digest(structured) != summary['output_sha256']:
            raise ValueError('El corpus estructurado no está validado')
        if any(digest(ROOT/path)!=fingerprint for path,fingerprint in summary['input_json_sha256'].items()):
            raise ValueError('Cambió un JSON estructurado; vuelve a generar los chunks')
        return [structured]
    return [ROOT / path for path in DEFAULT_CHUNKS]


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def check_origin(meta):
    kind = meta.get('document_type')
    if kind not in ('pdf', 'wikipedia', 'html'):
        raise ValueError('document_type debe ser pdf, wikipedia o html')
    if not (meta.get('document') or meta.get('title')) or not meta.get('source'):
        raise ValueError('Faltan título/documento o fuente')
    if not (meta.get('document_path') or meta.get('url') or meta.get('permanent_url')):
        raise ValueError('Falta la procedencia del documento')
    if kind == 'pdf':
        page = meta.get('page')
        if type(page) is not int or page < 1:
            raise ValueError('El PDF requiere una página real entera y positiva')
        if any(meta.get(key, page) != page for key in ('page_start', 'page_end')):
            raise ValueError('El chunk PDF debe corresponder a una página')
    else:
        if meta.get('page') is not None:
            raise ValueError('Wikipedia/HTML no tienen páginas físicas')
        if not meta.get('section_id') or not isinstance(meta.get('section_path'), list):
            raise ValueError('Faltan la sección o su jerarquía')
        if type(meta.get('section_index')) is not int or meta['section_index'] < 0:
            raise ValueError('section_index debe identificar la sección original')
        if kind == 'wikipedia' and not all(meta.get(key) for key in ('page_id', 'revision_id', 'permanent_url')):
            raise ValueError('Wikipedia requiere sus identificadores y URL permanente originales')


def chunks(paths):
    for path in paths:
        with path.open(encoding='utf-8-sig') as stream:
            for number, line in enumerate(stream, 1):
                try:
                    if not line.strip():
                        raise ValueError('Línea vacía')
                    row = json.loads(line)
                    text = row.pop('text')
                    if not isinstance(text, str) or not text.strip():
                        raise ValueError('Chunk sin texto')
                    if not row.get('document') and row.get('title'):
                        row['document'] = row['title']
                    # El formato PDF original no incluía document_type.
                    if 'document_type' not in row and str(row.get('document', '')).lower().endswith('.pdf'):
                        row['document_type'] = 'pdf'
                    if not isinstance(row.get('chunk_id'), str) or not row['chunk_id'] or not row.get('document_id'):
                        raise ValueError('Faltan identificadores originales')
                    if type(row.get('chunk_index')) is not int or row['chunk_index'] < 0:
                        raise ValueError('chunk_index incorrecto')
                    check_origin(row)
                    additional = row.get('additional_sources', [])
                    if not isinstance(additional, list):
                        raise ValueError('additional_sources debe ser una lista')
                    for origin in additional:
                        check_origin(origin)
                    yield row, text
                except (ValueError, KeyError, TypeError, AttributeError) as error:
                    raise ValueError(f'{path}:{number}: {error}') from error


def preflight(paths):
    if not paths or len(set(paths)) != len(paths):
        raise ValueError('Indica archivos de chunks distintos')
    fingerprints = {str(path): digest(path) for path in paths}
    ids, documents, texts = set(), set(), Counter()
    kinds = Counter()
    for meta, text in chunks(paths):
        cid = meta['chunk_id']
        if cid in ids:
            raise ValueError('Chunk ID repetido entre las entradas: ' + cid)
        ids.add(cid)
        documents.add((meta['document_type'], str(meta['document_id'])))
        kinds[meta['document_type']] += 1
        texts[hashlib.sha256(text.encode('utf-8')).hexdigest()] += 1
    if not ids:
        raise ValueError('No hay chunks')
    return dict(chunks=len(ids), document_identifiers=len(documents), by_type=dict(kinds),
                duplicate_text_groups=sum(count > 1 for count in texts.values()),
                input_sha256=fingerprints)


def prefix(meta):
    # Mantener los dos formatos de contexto que ya se utilizaban en el corpus.
    start = f"passage: Source: {meta['source']}. "
    if 'original_catalog_record' in meta:
        start += f"Document: {meta.get('document') or meta['title']}. "
        if meta.get('page') is not None:
            start += f"Page: {meta['page']}. "
        if meta.get('section_path'):
            start += 'Section: ' + ' > '.join(meta['section_path']) + '. '
        return start
    if meta['document_type'] == 'pdf':
        start += f"Document: {meta.get('document') or meta['title']}. Page: {meta['page']}. "
        if meta.get('section_path'):
            start += 'Section: ' + ' > '.join(meta['section_path']) + '. '
        return start
    path = ' > '.join(meta['section_path']) or meta.get('section_title')
    section = f'Section: {path}. ' if path else ''
    return start + f"Article: {meta.get('title') or meta['document']}. " + section


def segments(tokenizer, context, text):
    budget = EMBEDDING_LIMIT - len(tokenizer.encode(context)) - 16
    if budget <= EMBEDDING_OVERLAP:
        raise ValueError('Los metadatos ocupan demasiado contexto')
    offsets = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                        verbose=False)['offset_mapping']
    if not offsets:
        raise ValueError('Texto sin tokens')
    start = covered = 0
    while True:
        end = min(start + budget, len(offsets))
        left = offsets[start][0] if start else 0
        right = len(text) if end == len(offsets) else offsets[end][0]
        part = text[left:right]
        length = len(tokenizer.encode(context + part, verbose=False))
        if not part.strip() or length > EMBEDDING_LIMIT or left > covered or right <= covered:
            raise ValueError('Segmentación inválida o pérdida de contenido')
        yield part, start, end, left, right, length
        covered = right
        if end == len(offsets):
            break
        start = end - EMBEDDING_OVERLAP


def records(paths, tokenizer):
    for meta, text in chunks(paths):
        context = prefix(meta)
        for index, (part, start, end, left, right, length) in enumerate(segments(tokenizer, context, text)):
            metadata = dict(meta, original_chunk_id=meta['chunk_id'], segment_index=index,
                            token_start=start, token_end=end, segment_char_start=left,
                            segment_char_end=right, input_tokens=length, embedding_prefix=context)
            if meta['document_type'] != 'pdf':
                metadata['page_is_null'] = True
            yield dict(id=f"{meta['chunk_id']}_s{index}", text=part, prefix=context, metadata=metadata)


def chroma_metadata(meta):
    result = {}
    for key, value in meta.items():
        if value is None:
            continue
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False, allow_nan=False)
        if type(value) not in (str, bool, int, float) or (type(value) is float and not np.isfinite(value)):
            raise ValueError('Metadato incompatible con Chroma: ' + key)
        result[key] = value
    return result


def load_model(device):
    os.environ['HF_HUB_OFFLINE'] = '1'
    import torch
    from sentence_transformers import SentenceTransformer
    if device == 'cuda' and not torch.cuda.is_available():
        raise ValueError('CUDA no está disponible en este entorno')
    torch.set_num_threads(min(6, torch.get_num_threads()))
    model = SentenceTransformer(EMBEDDING_MODEL, revision=EMBEDDING_REVISION,
                                device=device, local_files_only=True)
    if model.max_seq_length != EMBEDDING_LIMIT or model.get_embedding_dimension() != EMBEDDING_DIMENSION:
        raise ValueError('Modelo de embeddings incompatible')
    return model


def build_database(name, paths, batch_size=12, device='cpu', root=ROOT, model=None):
    path, collection_name = destination(name, root=root)
    if path.exists():
        raise FileExistsError('Ese destino ya existe; indica un nombre nuevo: ' + str(path))
    if batch_size < 1:
        raise ValueError('El lote debe ser positivo')
    paths = [Path(p).resolve() for p in paths]
    report = preflight(paths)
    print('Chunks:', report['chunks'], '· Por tipo:', report['by_type'], flush=True)
    print('Grupos de texto duplicado:', report['duplicate_text_groups'],
          '· Se conservan IDs y procedencias distintos.', flush=True)
    model = model if model is not None else load_model(device)

    import chromadb
    from chromadb.config import Settings
    path.mkdir(parents=True, exist_ok=False)
    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    collection = client.create_collection(collection_name, embedding_function=None,
        metadata={'hnsw:space': 'cosine', 'model': EMBEDDING_MODEL, 'revision': EMBEDDING_REVISION})
    stream = records(paths, model.tokenizer)
    count = maximum = 0
    while batch := list(islice(stream, batch_size)):
        vectors = model.encode([r['prefix'] + r['text'] for r in batch], batch_size=batch_size,
                               normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
        if (vectors.dtype != np.float32 or vectors.shape != (len(batch), EMBEDDING_DIMENSION)
                or not np.isfinite(vectors).all()
                or np.max(np.abs(np.linalg.norm(vectors, axis=1) - 1)) > 1e-5):
            raise ValueError('Embeddings inválidos: dimensión, float32, finitud o normalización')
        ids = [r['id'] for r in batch]
        metadata = [chroma_metadata(r['metadata']) for r in batch]
        collection.add(ids=ids, documents=[r['text'] for r in batch], metadatas=metadata, embeddings=vectors)
        stored = collection.get(ids=ids, include=['documents', 'metadatas', 'embeddings'])
        positions = {sid: index for index, sid in enumerate(stored['ids'])}
        if set(positions) != set(ids):
            raise ValueError('Faltan registros tras insertar')
        for index, row in enumerate(batch):
            pos = positions[row['id']]
            if (stored['documents'][pos] != row['text'] or stored['metadatas'][pos] != metadata[index]
                    or not np.allclose(stored['embeddings'][pos], vectors[index], rtol=0, atol=1e-6)):
                raise ValueError('Lectura distinta tras insertar: ' + row['id'])
        count += len(batch)
        maximum = max(maximum, *(r['metadata']['input_tokens'] for r in batch))
        print(count, 'segmentos guardados en Chroma', flush=True)
        del vectors, stored, batch
    if not count or collection.count() != count:
        raise ValueError('Construcción incompleta')
    if any(digest(Path(p)) != fingerprint for p, fingerprint in report['input_sha256'].items()):
        raise ValueError('Los chunks han cambiado durante la construcción')
    ready = dict(collection=collection_name, count=count, model=EMBEDDING_MODEL,
                 revision=EMBEDDING_REVISION, dimension=EMBEDDING_DIMENSION,
                 normalized=True, max_input_tokens=maximum, overlap_tokens=EMBEDDING_OVERLAP,
                 input_chunks=report, storage='Embeddings únicamente dentro de ChromaDB')
    # Marcador de integridad dentro del directorio de la base; nunca contiene vectores.
    (path / 'ready.json').write_text(json.dumps(ready, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Base terminada:', collection_name, '· Registros:', count, flush=True)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nombre', required=True, help='Nombre de una base nueva; nunca sobrescribe otra')
    parser.add_argument('--chunks', nargs='+', type=Path, help='JSONL explícitos; por defecto utiliza el corpus completo')
    parser.add_argument('--batch-size', type=int, default=12)
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cpu')
    args = parser.parse_args()
    paths = args.chunks or default_paths()
    build_database(args.nombre, paths, args.batch_size, args.device)


if __name__ == '__main__':
    main()
