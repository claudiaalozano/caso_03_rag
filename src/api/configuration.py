"""Selección explícita de una reconstrucción E5, sin cambiar la colección por defecto."""
import json
from src.rag import rag_documental as rag
from src.embeddings import generate_embeddings_v2 as e5
from src.embeddings.rebuild_chroma import destination


def select_build(name):
    if not name:
        return
    path, collection = destination(name)
    ready = json.loads((path / 'ready.json').read_text(encoding='utf-8'))
    if (ready['collection'] != collection or ready['model'] != rag.EMBEDDING_MODEL
            or ready['revision'] != e5.REVISION or ready['count'] < 1
            or not (path / 'chroma.sqlite3').is_file()):
        raise ValueError('Base incompleta o incompatible')
    if rag.collection is not None:
        raise RuntimeError('Selecciona la colección antes de cargar el recuperador')
    rag.DB_DIR, rag.COLLECTION_NAME = path, collection
    rag.load_retriever()
    if rag.collection.count() != ready['count']:
        raise ValueError('El recuento difiere del registrado en la construcción')
