"""Medición local de la ruta y el contexto de Flask, sin generación."""
import argparse
import json
import time
from pathlib import Path
from unittest.mock import patch

from src.api.main import app
from src.evaluation.inspect_rag import rag, select_build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', required=True)
    parser.add_argument('--run', required=True, choices=('antes', 'despues', 'control'))
    parser.add_argument('--ids', nargs='+')
    args = parser.parse_args()
    questions = dict(line.split(' ', 1) for line in Path(__file__).with_name(
        'preguntas_historia.txt').read_text(encoding='utf-8-sig').splitlines() if line)
    output = rag.ROOT / 'data/evaluation/historia' / args.build / args.run
    print('Cargando colección y modelos locales…', flush=True)
    select_build(args.build)
    output.mkdir(parents=True, exist_ok=True)
    with (app.test_client() as client,
          patch.object(rag, 'call_claude', side_effect=AssertionError('API bloqueada')) as api,
          patch.object(rag, 'generate_answer', return_value=(rag.REFUSAL, set())) as spy):
        for key in args.ids or questions:
            q = questions[key]
            start = time.monotonic()
            spy.reset_mock()
            parts = rag.split_mixed_question(q)
            route = 'mixta' if parts else 'numérica' if rag.needs_series(q) else 'documental'
            result = client.post('/api/question', json={'question': q})
            api.assert_not_called()
            docs = spy.call_args.args[1] if spy.called else []
            row = dict(question=q, route=route, collection=rag.COLLECTION_NAME,
                       status=result.status_code, documents=docs)
            (output / (key + '.json')).write_text(json.dumps(row, ensure_ascii=False), encoding='utf-8')
            print(key, result.status_code, route, len(docs), round(time.monotonic()-start, 1),
                  [d.get('id') for d in docs], flush=True)
            if result.status_code != 200:
                raise RuntimeError(f'Falló Flask en {key}')


if __name__ == '__main__':
    main()
