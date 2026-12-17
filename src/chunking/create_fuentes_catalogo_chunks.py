"""Fragmentación validada del catálogo nuevo. Sin embeddings ni ChromaDB."""
import json
import re
from collections import Counter
from pathlib import Path

from src.ingestion import fuentes_catalogo as catalog
from src.preprocessing import extract_fuentes_catalogo as extraction
from src.chunking.create_wikipedia_chunks_v2 import windows, CHUNK_SIZE, OVERLAP

OUTPUT = catalog.WORK / 'chunks/documentos.jsonl'


def locations(doc):
    if doc['document_type']=='pdf' and doc.get('sections'):
        from src.chunking.create_structured_chunks import locations as structured_locations
        yield from structured_locations(doc)
        return
    if doc['document_type'] == 'pdf':
        for page in doc['pages']:
            yield page['text'], dict(page=page['page'],page_start=page['page'],page_end=page['page'],
                 section_id=f"{doc['document_id']}_p{page['page']}",section_index=None,
                 section_title=None,section_level=None,section_path=[],raw_heading='')
    else:
        paths = {}
        for section in doc['sections']:
            parent = section['parent_section_id']
            path = list(paths[parent]) if parent else []
            if section['section_title']:
                path.append(section['section_title'])
            paths[section['section_id']] = path
            yield section['text'], {**section, 'section_path':path,'page':None}


def build(documents, blocked):
    unique = {}
    ids = set()
    skipped = []
    overlaps = 0
    counts = Counter()
    for path, doc in documents:
        if catalog.digest((catalog.ROOT/doc['document_path']).read_bytes()) != doc['content_sha256']:
            raise ValueError(f'Original alterado: {path}')
        base = {k:v for k,v in doc.items() if k not in {
            'sections','pages','pdf_outline','characters','total_pages','total_sections','page'}}
        base['json_path'] = path.relative_to(catalog.ROOT).as_posix()
        counts[doc['document_type']] += 1
        for text, location in locations(doc):
            if (doc['document_path'], location['page']) in blocked:
                skipped.append(dict(document=doc['document'],page=location['page'],
                                    text=text,reason='grafico_pendiente_de_revision'))
                continue
            if doc['document_type']=='pdf' and re.fullmatch(
                    r'(?:annex(?:es)?|anexos?|statistical annex|\d+)[\s\d]*',text.strip(),re.I):
                skipped.append(dict(document=doc['document'],page=location['page'],
                                    text=text,reason='rotulo_o_numero_de_pagina'))
                continue
            if not text.strip():
                skipped.append(dict(document=doc['document'],page=location['page'],
                                    section_id=location['section_id'],reason='sin_texto'))
                continue
            previous = None
            reconstructed = ''
            for index,(start,end,left,right) in enumerate(windows(text)):
                body = text[left:right]
                cid = f"{location['section_id']}"+(f"_p{location['page']}" if doc['document_type']=='pdf' and doc.get('sections') else '')+f'_c{index}'
                if cid in ids or not 1 <= len(body.split()) <= CHUNK_SIZE:
                    raise ValueError(f'ID duplicado o longitud incorrecta: {cid}')
                ids.add(cid)
                if previous:
                    if previous[0] - start != OVERLAP or previous[1].split()[-OVERLAP:] != body.split()[:OVERLAP]:
                        raise ValueError('Solapamiento incorrecto')
                    overlaps += 1
                else:
                    reconstructed = text[:left]
                reconstructed += body[max(0,len(reconstructed)-left):]
                previous = end, body
                meta = {**base, **{k:v for k,v in location.items() if k!='text'},
                        'chunk_id':cid,'chunk_index':index,'word_start':start,'word_end':end,
                        'char_start':left,'char_end':right,
                        'leading_whitespace':text[:left] if start==0 else '',
                        'trailing_whitespace':text[right:] if end==len(text.split()) else ''}
                if body in unique:
                    unique[body]['additional_sources'].append(meta)
                else:
                    unique[body] = dict(meta,text=body,additional_sources=[])
            reconstructed += text[len(reconstructed):]
            if reconstructed != text:
                raise ValueError('Reconstrucción incorrecta')
    return list(unique.values()),dict(documents=dict(counts),unique_chunks=len(unique),
        source_occurrences=len(ids),shared_occurrences=len(ids)-len(unique),
        overlaps_checked=overlaps,skipped=skipped,chunk_words=CHUNK_SIZE,overlap_words=OVERLAP)


def main():
    validation = catalog.read(catalog.WORK/'validacion_json.json')
    if validation['errors'] or validation['extra_json']:
        raise ValueError('Hay errores pendientes en la validación JSON')
    registry = catalog.read(catalog.WORK/'descargas.json')
    registered = {row['archivo'].replace('\\','/'):row['sha256'] for row in registry.values()
                  if row['fuente']['tipo']=='documentos'}
    docs=[]
    for path in sorted(extraction.OUT.rglob('*.json')):
        doc=catalog.read(path)
        if registered.get(doc['document_path'].replace('\\','/')) != doc['content_sha256']:
            raise ValueError(f'JSON sin correspondencia en el registro: {path}')
        docs.append((path,doc))
    if len(docs) != validation['total']:
        raise ValueError('Cambió el número de JSON. Repite su validación')
    blocked={(r['pdf'].replace('\\','/'),r['page']) for r in validation['chart_pages_pending']}
    rows,summary=build(docs,blocked)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    temp=OUTPUT.with_suffix('.tmp')
    with temp.open('w',encoding='utf-8',newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    with temp.open(encoding='utf-8') as stream:
        count=sum(1 for line in stream if json.loads(line)['text'].strip())
    if count!=len(rows):
        raise ValueError('Lectura del JSONL incompleta')
    temp.replace(OUTPUT)
    summary['input_sha256']={p.relative_to(catalog.ROOT).as_posix():catalog.digest(p.read_bytes()) for p,_ in docs}
    summary['output_sha256']=catalog.digest(OUTPUT.read_bytes())
    catalog.save(OUTPUT.with_name('resumen.json'),summary)
    print('Documentos',len(docs),'chunks únicos',len(rows),
          'procedencias compartidas',summary['shared_occurrences'],
          'solapamientos verificados',summary['overlaps_checked'],flush=True)
    print('Gráficos apartados',len(blocked),'máximo de palabras',CHUNK_SIZE,'solapamiento',OVERLAP)
    print('Guardado en',OUTPUT)


if __name__ == '__main__':
    main()
