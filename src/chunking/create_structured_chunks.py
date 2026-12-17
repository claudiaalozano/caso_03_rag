"""Une el corpus estructurado sin mezclar páginas ni secciones independientes."""
import hashlib
import json
from collections import Counter

from src.config import ROOT
from src.ingestion.fuentes_catalogo import read, save
from src.ingestion.wikipedia_structured import OUT as WIKI
from src.preprocessing.pdf_structure import OUT as PDF
from src.chunking.create_wikipedia_chunks_v2 import windows, CHUNK_SIZE, OVERLAP

OUTPUT = ROOT / 'data/processed/chunks/structured_documents.jsonl'


def load_documents():
    wiki_report=read(WIKI/'resumen.json',{})
    pdf_report=read(PDF/'resumen.json',{})
    if not wiki_report.get('complete') or not pdf_report.get('complete'):
        raise ValueError('Completa primero las extracciones de Wikipedia y PDF; no se omitirá parte del corpus')
    paths={}
    for entry in read(WIKI/'estado.json',{}).values():
        path=ROOT/entry['json_path']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('JSON Wikipedia alterado: '+str(path))
        paths[path]=read(path)
    for entry in pdf_report['documents']:
        path=ROOT/entry['json_path']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('JSON PDF alterado: '+str(path))
        paths[path]=read(path)
    for path in sorted((ROOT/'data/experiments/fuentes_catalogo/json/web_federalreservehistory').glob('*.json')):
        paths[path]=read(path)
    if not paths:
        raise ValueError('No hay documentos')
    return sorted(paths.items())


def locations(doc):
    for section in doc['sections']:
        meta={k:v for k,v in section.items() if k not in ('text','page_spans')}
        if doc['document_type']=='pdf':
            for span in section['page_spans']:
                yield span['text'],dict(meta,page=span['page'],page_label=span.get('page_label'),
                    section_page_start=section.get('page_start'),section_page_end=section.get('page_end'),
                    page_start=span['page'],page_end=span['page'],source_page_char_start=span['char_start'])
        else:
            if 'section_path' not in meta:
                path=[]; current=section
                lookup={s['section_id']:s for s in doc['sections']}
                while current:
                    if current['section_title']:
                        path.insert(0,current['section_title'])
                    current=lookup.get(current.get('parent_section_id'))
                meta['section_path']=path
            yield section['text'],dict(meta,page=None)


def build(documents, blocked=()):
    unique={}; ids=set(); counts=Counter(); skipped=0; overlaps=0
    for path,doc in documents:
        counts[doc['document_type']]+=1
        base={k:v for k,v in doc.items() if k not in ('sections','pages','pdf_outline','characters','total_pages','total_sections')}
        base['json_path']=path.relative_to(ROOT).as_posix()
        for text,where in locations(doc):
            if (doc['document_path'],where['page']) in blocked:
                skipped+=1
                continue
            if not text.strip():
                skipped+=1
                continue
            previous=None
            recovered=''
            for index,(start,end,left,right) in enumerate(windows(text)):
                part=text[left:right]
                cid=f"{where['section_id']}"+(f"_p{where['page']}" if where['page'] else '')+f'_c{index}'
                if cid in ids or not 1<=len(part.split())<=CHUNK_SIZE:
                    raise ValueError('ID o tamaño de chunk incorrecto')
                ids.add(cid)
                if previous:
                    if previous[0]-start!=OVERLAP or previous[1].split()[-OVERLAP:]!=part.split()[:OVERLAP]:
                        raise ValueError('Solapamiento incorrecto')
                    overlaps+=1
                else:
                    recovered=text[:left]
                recovered+=part[max(0,len(recovered)-left):]
                previous=end,part
                meta=dict(base,**where,chunk_id=cid,chunk_index=index,word_start=start,word_end=end,
                          char_start=left,char_end=right)
                if where['page']:
                    meta['source_page_char_start']=where['source_page_char_start']+left
                    meta['source_page_char_end']=where['source_page_char_start']+right
                    if doc.get('url'):
                        meta['section_url']=doc['url'].split('#')[0]+'#page='+str(where['page'])
                if part in unique:
                    unique[part]['additional_sources'].append(meta)
                else:
                    unique[part]=dict(meta,text=part,additional_sources=[])
            recovered+=text[len(recovered):]
            if recovered!=text:
                raise ValueError('Pérdida de texto al crear chunks')
    return list(unique.values()),dict(documents=dict(counts),unique_chunks=len(unique),source_occurrences=len(ids),
        shared_sources=len(ids)-len(unique),empty_locations=skipped,overlaps_checked=overlaps,
        chunk_words=CHUNK_SIZE,overlap_words=OVERLAP)


def main():
    documents=load_documents()
    blocked={(r['pdf'].replace('\\','/'),r['page']) for r in read(ROOT/'data/experiments/fuentes_catalogo/revision_pdf.json',[])
             if r.get('manual_review')=='grafico_no_recuperado_como_texto'}
    rows,summary=build(documents,blocked)
    summary['graph_pages_pending']=len(blocked)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    temporary=OUTPUT.with_suffix('.tmp')
    with temporary.open('w',encoding='utf-8',newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    temporary.replace(OUTPUT)
    summary['output_sha256']=hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    summary['input_json_sha256']={path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest()
                                  for path,doc in documents}
    summary['complete']=True
    save(OUTPUT.with_suffix('.summary.json'),summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('input_json_sha256','output_sha256')},ensure_ascii=False),flush=True)
    print(OUTPUT,flush=True)


if __name__=='__main__':
    main()
