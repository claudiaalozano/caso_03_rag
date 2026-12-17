"""Ampliación opcional y aislada. Ejecutar cada etapa por separado."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import requests

from src.chunking import create_wikipedia_chunks_v2 as chunks
from src.ingestion.download_wikipedia_expansion import fetch, session, slugify
from src.preprocessing import extract_wikipedia_json as extraction

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'data/experiments/historia'
DATA = ROOT / 'data/processed'
ADDITIONS = 'wikipedia_historia_adiciones.jsonl'
VECTORS = 'embeddings_historia'
# Son candidatos de búsqueda. La API puede redirigirlos o rechazarlos.
TOPICS = {
    'agricultura': ['Green Revolution', 'Norman Borlaug', 'Haber process'],
    'salud': ['History of penicillin', 'Alexander Fleming'],
    'transporte': ['Containerization', 'Malcom McLean', 'Intermodal container'],
    'tecnologia': ['Transistor', "Moore's law", 'Fiber-optic communication',
                   'Electronic trading', 'SWIFT'],
    'politica': ['Stagflation', 'Post-war consensus', 'Keynesian economics'],
    'comercio': ['Protectionism', 'Smoot–Hawley Tariff Act', 'Nearshoring',
                 'Geoeconomics', 'Industrial policy', '2021–2023 global supply chain crisis'],
    'energia': ['History of nuclear power', 'Three Mile Island accident',
                'Critical raw materials', 'Energy transition'],
    'guerras_siglo_20': ['World War I', 'Aftermath of World War I', 'Spanish Civil War',
                         'Economy of Spain (1939–1959)', 'World War II', 'The Holocaust',
                         'United Nations', 'Decolonization', 'Yugoslav Wars'],
    'economia_siglo_20': ['Welfare state', 'Mass production', 'Post-Soviet states',
                          'Transition economy'],
    'conflictos_siglo_21': ['War in Afghanistan (2001–2021)', 'Iraq War',
                             'Syrian civil war', 'Libyan civil war (2011)',
                             'Yemeni civil war (2014–present)', 'War in the Sahel',
                             'Gaza war', 'Sudanese civil war (2023–present)'],
    'ia_y_economia': ['Workplace impact of artificial intelligence',
                      'Generative artificial intelligence', 'Technological unemployment',
                      'AI boom', 'Artificial intelligence industry in the United Kingdom',
                      'Cryptocurrency'],
    'acontecimientos_siglo_21': [
        'September 11 attacks', 'Economic effects of the September 11 attacks',
        'Pink tide', '2000s commodities boom', 'Arab Spring',
        'Israeli–Palestinian conflict', 'Euromaidan',
        'Annexation of Crimea by the Russian Federation', 'War in Donbas (2014–2022)',
        'HIV/AIDS', 'Management of HIV/AIDS', 'HIV/AIDS in Africa',
        'Belt and Road Initiative', 'China–United States trade war',
        'Right-wing populism',
    ],
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def signature(body):
    return hashlib.sha256(body).hexdigest()


def download():
    catalog = WORK / extraction.INDEX
    added = read(catalog) if catalog.exists() else {}
    previous = list(read(ROOT / extraction.INDEX).values()) + list(added.values())
    pages = {str(a['page_id']) for a in previous if a.get('page_id')}
    names = {a['title'].casefold() for a in previous if a.get('title')}
    hashes = {a.get('content_sha256') for a in previous}
    errors = {}
    with session() as client:
        for topic, titles in TOPICS.items():
            for title in titles:
                if title in added or title.casefold() in names:
                    continue
                try:
                    article = fetch(client, title)
                    page = str(article['page_id'])
                    canonical = article['title']
                    digest = article['content_sha256']
                    if page in pages or canonical.casefold() in names or digest in hashes:
                        print('Ya existe', title, '→', canonical)
                        continue
                    body = article.pop('text')
                    if (len(body.split()) < 120 or '(disambiguation)' in canonical.casefold()
                            or 'may refer to:' in body[:300].lower()):
                        raise ValueError('Texto muy breve o desambiguación')
                    path = extraction.WIKI / topic / f'{page}_{slugify(canonical)}.txt'
                    dest = WORK / path
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists() and signature(dest.read_bytes()) != digest:
                        raise ValueError('Existe un TXT diferente en el destino')
                    if not dest.exists():
                        dest.write_text(body, encoding='utf-8', newline='')
                    added[title] = dict(article, topic=topic, file=path.as_posix())
                    save(catalog, added)
                    pages.add(page)
                    names.add(canonical.casefold())
                    hashes.add(digest)
                    print('Guardado', title, '→', canonical, article['permanent_url'], flush=True)
                except (requests.RequestException, ValueError, RuntimeError, LookupError) as err:
                    errors[title] = str(err)
                    print('Pendiente', title, str(err)[:180])
                time.sleep(1)
    save(WORK / 'pendientes.json', errors)
    print('Artículos nuevos acumulados', len(added), 'pendientes', len(errors))
    if not added:
        raise SystemExit('Sin artículos nuevos. Revisa pendientes.json.')


def verify_files():
    items = read(WORK / extraction.INDEX)
    if not items or {a['file'] for a in items.values()} != {
            p.relative_to(WORK).as_posix() for p in (WORK / extraction.WIKI).rglob('*.txt')}:
        raise ValueError('Los TXT de la ampliación no coinciden con el índice')
    for article in items.values():
        if signature((WORK / article['file']).read_bytes()) != article['content_sha256']:
            raise ValueError('TXT alterado ' + article['file'])
    return signature((WORK / extraction.INDEX).read_bytes())


def process():
    fingerprint = verify_files()
    if extraction.extract(WORK):
        raise ValueError('Error de extracción')
    chunks.main(WORK)
    from src.embeddings.rebuild_chroma import INPUTS
    known = set()
    for files in INPUTS.values():
        for filename in files:
            with (DATA / 'chunks' / filename).open(encoding='utf-8') as f:
                known.update(json.loads(line)['text'] for line in f)
    path = DATA / 'chunks' / ADDITIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    count = skipped = 0
    prefix = WORK.relative_to(ROOT)
    with (WORK / chunks.OUTPUT).open(encoding='utf-8') as src, temp.open('w', encoding='utf-8') as dst:
        for row in map(json.loads, src):
            if row['text'] in known:
                skipped += 1
                continue
            known.add(row['text'])
            for meta in [row, *row['additional_sources']]:
                for field in ('document_path', 'metadata_source_path', 'json_path', 'hierarchy_source'):
                    if meta.get(field):
                        meta[field] = (prefix / meta[field]).as_posix()
            print(json.dumps(row, ensure_ascii=False), file=dst)
            count += 1
    if not count:
        raise ValueError('Sin fragmentos nuevos')
    temp.replace(path)
    save(WORK / 'procesado.json', dict(index=fingerprint, chunks=signature(path.read_bytes())))
    print('Nuevos', count, 'ya presentes', skipped)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['lista','descargar','procesar','vectores','validar','crear'])
    parser.add_argument('--nombre')
    args = parser.parse_args()
    if args.stage == 'lista':
        for topic, titles in TOPICS.items():
            print(topic, '·', ', '.join(titles))
        return
    if args.stage == 'descargar':
        return download()
    if args.stage == 'procesar':
        return process()
    if read(WORK / 'procesado.json') != dict(index=verify_files(),
            chunks=signature((DATA / 'chunks' / ADDITIONS).read_bytes())):
        raise ValueError('Ha cambiado la entrada. Repite procesar y vectores.')
    if args.stage == 'vectores':
        from src.embeddings.generate_wikipedia_embeddings_v3 import main as generate
        return generate(ADDITIONS, DATA / VECTORS)
    from src.embeddings import rebuild_chroma as rebuild
    inputs = {**rebuild.INPUTS, VECTORS: (ADDITIONS,)}
    if args.stage == 'validar':
        print('Segmentos validados', sum(1 for _ in rebuild.records(inputs)))
        return
    if not args.nombre:
        parser.error('crear requiere --nombre')
    if rebuild.destination(args.nombre)[0].exists():
        parser.error('Ese destino ya existe. Escoge un nombre nuevo.')
    rebuild.build(args.nombre, inputs)


if __name__ == '__main__':
    main()
