"""Ejecutar desde la raíz con python -m src.evaluation.hybrid_audit. Sin Claude."""
import json
from pathlib import Path
from statistics import mean

from src import rag_documental as r
from .compare_v1_v2 import QUESTIONS
from .comparison_report import metrics

OUT = r.ROOT / 'data/evaluation/hybrid'
EXTRA = [
    '¿Cómo se propagó la crisis desde Tailandia en 1997 a otras economías asiáticas?',
    '¿Qué es la expansión cuantitativa?',
    '¿Cómo evolucionó la industria tras la Segunda Guerra Mundial?',
    '¿Qué relación hubo entre la pandemia y los problemas de suministro?',
    '¿Cómo influyó la globalización en la desigualdad?',
    '¿Qué obstáculos plantea la descarbonización al crecimiento?',
    '¿Por qué subió el precio del petróleo en 1979?',
    '¿Qué función tuvo el patrón oro?',
    '¿Qué cambios propuso el Consenso de Washington?',
    '¿Cómo afectaron las hipotecas de alto riesgo al sistema financiero?',
]


def search(question):
    batches = []
    for query in [question] + [part + ' | ' + question for part in r.subqueries(question)]:
        candidates = r.retrieve_multi_query(query)
        top = r.rerank(query, candidates)
        batches.append(dict(query=query, pool=candidates, top=[x['id'] for x in top],
                            ranked=[x['id'] for x in r.diversify(candidates, 10)]))
    return batches


def run():
    words = json.loads((OUT/'word.json').read_text(encoding='utf8'))
    bank = {f"W{x['id']}": x['question'] for x in words}
    bank.update({f'B{i}': q for i, q in enumerate(QUESTIONS, 1)})
    bank.update({f'N{i}': q for i, q in enumerate(EXTRA, 1)})
    r.load_retriever()
    for v in ['v1','v2']:
        r.collection = r.chroma_client.get_collection('economic_history_e5_'+v, embedding_function=None)
        print(v, r.collection.count(), flush=True)
        with (OUT/f'{v}.jsonl').open('w', encoding='utf8') as f:
            for key, q in bank.items():
                batches = search(q)
                print(json.dumps(dict(key=key, question=q, batches=batches), ensure_ascii=False),
                      file=f, flush=True)
                print(v, key, flush=True)


def report():
    refs = json.loads(Path(__file__).with_name('references_v1_v2.json').read_text(encoding='utf8'))
    for v in ['v1', 'v2']:
        groups = [[], [], []]
        before = (OUT.parent/'v1_vs_v2'/f'{v}.jsonl').read_text(encoding='utf8').splitlines()
        for line in (OUT/f'{v}.jsonl').open(encoding='utf8'):
            row = json.loads(line)
            if not row['key'].startswith('B'):
                continue
            n = int(row['key'][1:])
            targets = {i:x for i,x in enumerate(refs) if x['question']==n}
            if not targets:
                continue
            old = json.loads(before[n-1])
            assert row['question']==old['question']
            by_id = {x['id']:x for x in old['candidates']}
            first = row['batches'][0]
            current = {x['id']:x for x in first['pool']}
            for scores, items in zip(groups, [[by_id[i] for i in old['top']],first['pool'],
                                               [current[i] for i in first['ranked']]]):
                scores.append(metrics(items, targets))
        for name, scores in zip(('before','rrf','reranked'),groups):
            print(v, name, len(scores), *(round(mean(values),4) for values in zip(*scores)),
                  sum(a>0 for a,b in scores))


if __name__ == '__main__':
    run()
    report()
