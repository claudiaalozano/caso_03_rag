"""Sondas de procedencia del Word. No forman parte del recuperador."""
import json
from .comparison_report import compact
from .hybrid_audit import OUT

# Pasajes de referencia localizados en los originales, no respuestas esperadas.
PROBES = {
    2: ['crop prices fell', 'farmers had lost their land'],
    3: ['spending on the war', 'stimulated factory production'],
    7: ['stability of exchange rates and financial flows'],
    8: ['speed reconstruction after the Second World War'],
    9: ['convertibility of the United States dollar to gold'],
    10: ['decided to let their currencies float'],
    14: ['export-oriented economic strategy'],
    15: ['caused inflation to jump'],
    19: ['worldwide gross domestic product'],
    20: ['contraction in GDP'],
    21: ['unemployment rate had risen to 25'],
    23: ['notes and coins began to circulate'],
    25: ['contraction in GDP','increasing real debt burdens'],
    27: ['inflationary pressures and slower growth']
}


def inspect():
    report = {}
    for version in ('v1','v2'):
        prior = {x['id']:x for x in map(json.loads,(OUT/f'legacy_{version}.jsonl').open(encoding='utf8'))}
        items = {}
        with (OUT/f'{version}.jsonl').open(encoding='utf8') as f:
            for row in map(json.loads,f):
                if not row['key'].startswith('W'):
                    continue
                i = int(row['key'][1:])
                if i not in PROBES:
                    continue
                batch = row['batches'][0]
                ids = {x['id']:x for x in batch['pool']}
                top = [ids[k] for k in batch['top']]
                def hits(records):
                    return [x['id'] for x in records if any(
                        compact(p) in compact(x['text']) for p in PROBES[i])]
                items[i] = dict(before=prior[i].get('kept',[]),pool=hits(batch['pool']),
                                top=hits(top), sources=[dict(id=x['id'],document=x['metadata']['document'],
                                page=x['metadata'].get('page'),section=x['metadata'].get('section_index'),
                                score=x['rerank_score']) for x in top])
        report[version]=items
        print(version, [(k,len(v['before']),len(v['pool']),len(v['top'])) for k,v in items.items()])
    (OUT/'probes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')


if __name__ == '__main__':
    inspect()
