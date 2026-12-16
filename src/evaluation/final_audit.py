"""Auditoría real por Flask. Cada ejecución conserva una traza independiente."""
import hashlib
import json
from contextlib import ExitStack
from unittest.mock import patch

from src.api.main import app
from .hybrid_audit import OUT, r


def record(trace, name):
    original = getattr(r, name)

    def call(*args, **kwargs):
        result = original(*args, **kwargs)
        entry = dict(result=result)
        if name in ('rerank', 'retrieve_multi_query'):
            entry['query'] = args[0]
        if name == '_review_documentary_answer':
            entry['draft'] = args[1]
        if name == 'generate_answer':
            entry['context'] = args[1]
            entry['result'] = result[0]
        trace.setdefault(name, []).append(entry)
        return result

    return patch.object(r, name, call)


def run():
    version = hashlib.sha256(open(r.__file__, 'rb').read()).hexdigest()
    questions = json.loads((OUT/'word.json').read_text(encoding='utf8'))
    path = OUT/f'final_{version[:10]}.jsonl'
    with path.open('x', encoding='utf8') as f, app.test_client() as client:
        for row in questions:
            q = row['question']
            trace = dict(id=row['id'], question=q, version=version, facets=r.subqueries(q))
            with ExitStack() as stack:
                for name in ('retrieve_multi_query','rerank','get_numeric_evidence',
                             'generate_answer','_review_documentary_answer'):
                    stack.enter_context(record(trace, name))
                response = client.post('/api/question', json={'question':q})
                trace.update(status=response.status_code, result=response.json)
                print(json.dumps(trace,ensure_ascii=False),file=f,flush=True)
                print(row['id'],response.status_code,flush=True)


if __name__ == '__main__':
    run()
