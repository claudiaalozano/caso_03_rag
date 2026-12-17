"""Inspección documental local o servidor temporal en un proceso independiente."""
import argparse
import json

if __name__ == '__main__':
    print('Iniciando Economic History AI. Cargando dependencias…', flush=True)

from src import rag_documental as rag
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
    rag.DB_DIR, rag.COLLECTION_NAME = path, collection
    rag.load_retriever()
    if rag.collection.count() != ready['count']:
        raise ValueError('El recuento difiere del registrado en la construcción')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', help='Nombre de la reconstrucción. Por defecto usa V1.')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--inspect', metavar='PREGUNTA')
    mode.add_argument('--ask', metavar='PREGUNTA', help='Usa la API de Anthropic, con coste.')
    mode.add_argument('--serve', type=int, metavar='PUERTO')
    args = parser.parse_args()
    if args.build:
        print('Comprobando la colección y cargando los modelos locales. '
              'Este paso puede tardar varios minutos.', flush=True)
    if args.serve is not None:
        print('Mantén abierta esta terminal. Espera a que Flask muestre '
              f'«Running on http://127.0.0.1:{args.serve}» antes de abrir la web.', flush=True)
    select_build(args.build)
    print('Colección:', rag.COLLECTION_NAME, flush=True)
    if args.inspect is not None:
        q = args.inspect.strip()
        if not rag.in_domain(q) or rag.split_mixed_question(q):
            parser.error('--inspect requiere una pregunta documental o numérica simple')
        analysis = rag.government_growth(rag.lookup_text(q))
        if analysis:
            answer, sources = analysis
            print(rag.validate_citations(answer, sources)[0])
            for i, source in enumerate(sources, 1):
                print(f"F{i}", source['metadata']['source'], source['text'])
            return
        if rag.needs_series(q):
            lookup = rag.lookup_text(q)
            series = rag.numeric_source(lookup, rag.get_numeric_evidence(lookup))
            print(series['text'] if series else rag.REFUSAL)
            return
        docs = rag.collect_documents(q)
        print('Fragmentos en el contexto:', len(docs))
        for i, doc in enumerate(docs, 1):
            print(f"F{i}", doc['id'], doc['ranks'], 'score', round(doc['total_score'], 3),
                  'vecino de', doc.get('adjacent_to', '—'))
        print(rag.build_context(docs))
        return
    from src.api.main import app
    if args.serve is not None:
        app.run(host='127.0.0.1', port=args.serve, debug=False, use_reloader=False)
        return
    rag.DEBUG = True
    with app.test_client() as client:
        response = client.post('/api/question', json={'question': args.ask})
        print('HTTP', response.status_code)
        print(json.dumps(response.get_json(), ensure_ascii=False, indent=2))
        if response.status_code != 200:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
