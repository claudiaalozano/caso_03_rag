"""Comprueba la instalación sin generar respuestas ni modificar bases."""
import argparse
import json
import os

import duckdb
import requests
from huggingface_hub import snapshot_download

from src.config import destination
from src.economics.consultas_economicas import DB_PATH
from src.rag import rag_documental as rag
from src.rag.llm import settings


def main():
    config = settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', default=os.getenv('RAG_BUILD') or None)
    parser.add_argument('--ollama', action='store_true', help='Consulta /api/tags sin generar texto')
    args = parser.parse_args()
    issues = []

    def check(label, operation):
        try:
            operation()
            print('OK', label, flush=True)
        except Exception as error:
            issues.append(label)
            # Evitar URLs con credenciales, claves y detalles internos en la salida.
            print('FALTA/ERROR', label, '(' + type(error).__name__ + ')', flush=True)

    for model, revision in ((rag.EMBEDDING_MODEL, rag.EMBEDDING_REVISION),
                            (rag.RERANKER_MODEL, rag.RERANKER_REVISION)):
        check(model, lambda m=model, r=revision: snapshot_download(m, revision=r, local_files_only=True))

    def database():
        if not DB_PATH.is_file():
            raise FileNotFoundError()
        with duckdb.connect(str(DB_PATH), read_only=True) as con:
            if con.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=\'main\'').fetchone()[0] == 0:
                raise ValueError('Base sin tablas')
    check('DuckDB relacional (lectura)', database)

    def collection():
        if args.build:
            path, name = destination(args.build)
            ready = json.loads((path / 'ready.json').read_text(encoding='utf-8'))
            if (ready['collection'] != name or ready['model'] != rag.EMBEDDING_MODEL
                    or ready['revision'] != rag.EMBEDDING_REVISION or ready['count'] < 1):
                raise ValueError('Manifiesto incompatible')
        else:
            path = rag.DB_DIR
        if not (path / 'chroma.sqlite3').is_file():
            raise FileNotFoundError()
    check('Archivos y manifiesto de Chroma (sin abrir la base)', collection)

    if config.provider == 'anthropic':
        def credentials():
            if not os.getenv('ANTHROPIC_API_KEY'):
                raise ValueError('Configura tu propia clave')
        check('ANTHROPIC_API_KEY configurada (sin verificar con la API)', credentials)
    elif args.ollama:
        def ollama():
            with requests.Session() as session:
                session.trust_env = False
                response = session.get(config.ollama_url + '/api/tags', timeout=5)
                response.raise_for_status()
                names = {m['name'] for m in response.json()['models']}
            if config.model not in names and config.model + ':latest' not in names:
                raise ValueError('Descarga el modelo configurado con ollama pull')
        check('Servidor Ollama y modelo instalado', ollama)
    print('Proveedor:', config.provider, '· Modelo:', config.model)
    print('Comprobación sin generación. La disponibilidad de un modelo no mide su fidelidad.')
    if issues:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
