"""Prueba con coste de API. Solo se envían las preguntas y los pasajes elegidos."""
import json
from unittest.mock import patch

from src.api.main import app
from .hybrid_audit import OUT, r


def run():
    questions = json.loads((OUT/'word.json').read_text(encoding='utf8'))
    with (OUT/'live.jsonl').open('w', encoding='utf8') as f, app.test_client() as client:
        for row in questions:
            q = row['question']
            with (patch.object(r, 'call_claude', wraps=r.call_claude) as calls,
                  patch.object(r, 'generate_answer', wraps=r.generate_answer) as drafts,
                  patch.object(r, 'retrieve_multi_query', wraps=r.retrieve_multi_query) as searches,
                  patch.object(r, '_review_documentary_answer', wraps=r._review_documentary_answer) as reviews):
                response = client.post('/api/question', json={'question':q})
                trace = dict(id=row['id'], status=response.status_code, result=response.json,
                             searches=searches.call_count, calls=calls.call_count,
                             reviews=reviews.call_count,
                             contexts=[[i.get('id','duckdb') for i in d.args[1]]
                                       for d in drafts.call_args_list])
                print(json.dumps(trace, ensure_ascii=False), file=f, flush=True)
                print(row['id'],response.status_code,calls.call_count,flush=True)
                if response.status_code!=200:
                    break


if __name__ == '__main__':
    run()
