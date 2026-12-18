"""PDF → páginas completas y jerarquía con intervalos exactos, sin inventar títulos."""
import argparse
import hashlib
import re
import unicodedata
from collections import Counter

import pymupdf

from src.config import ROOT
from src.ingestion.fuentes_catalogo import read, save
from src.preprocessing.document_sections import write_sections, prepare_sections

OUT = ROOT / 'data/processed/structured/pdf'


def compact(text):
    value=[]
    positions=[]
    for index,char in enumerate(text):
        for normalized in unicodedata.normalize('NFKD',char).lower():
            if normalized.isalnum():
                value.append(normalized)
                positions.append(index)
    return ''.join(value),positions


def extract_structure(path, document_id):
    with pymupdf.open(path) as pdf:
        # sort=True puede intercalar líneas de columnas independientes y romper los títulos.
        pages=[dict(page=i+1,text=p.get_text('text',sort=False),page_label=p.get_label() or None) for i,p in enumerate(pdf)]
        toc=pdf.get_toc()
        metadata=pdf.metadata
    if not any(page['text'].strip() for page in pages):
        raise ValueError('PDF sin texto extraíble: necesita OCR o revisión')
    warnings=[]
    anchors=[]
    normalized={}
    previous=(0,0)
    outline_parents=[]
    if toc:
        for number,(level,title,page) in enumerate(toc):
            while outline_parents and outline_parents[-1][0]>=level:
                outline_parents.pop()
            outline_parents.append((level,title))
            outline_path=[item[1] for item in outline_parents]
            if not title.strip() or not 1<=page<=len(pages):
                warnings.append(dict(type='marcador_no_localizable',title=title,page=page))
                continue
            if page not in normalized:
                normalized[page]=compact(pages[page-1]['text'])
            value,positions=normalized[page]
            target,_=compact(title)
            minimum=previous[1] if previous[0]==page else 0
            position=next((i for i in range(len(positions)) if positions[i]>=minimum),len(positions))
            candidates=[]
            found=value.find(target,position) if len(target)>=4 else -1
            while found>=0:
                first,last=positions[found],positions[found+len(target)-1]+1
                before=pages[page-1]['text'][pages[page-1]['text'].rfind('\n',0,first)+1:first]
                line_end=pages[page-1]['text'].find('\n',last)
                after=pages[page-1]['text'][last:line_end if line_end>=0 else len(pages[page-1]['text'])]
                if re.fullmatch(r'[\s\dIVXLCDM.:-]*',before,re.I) and not after.strip():
                    candidates.append(found)
                found=value.find(target,found+1)
            if len(candidates)!=1:
                warnings.append(dict(type='titulo_del_indice_no_encontrado_en_pagina',title=title,page=page))
                # No prolongar el capítulo anterior sobre un límite que no pudimos ubicar.
                if page>=previous[0]:
                    boundary=previous[1]-1 if page==previous[0] else 0
                    anchors.append(dict(page=page,start=max(0,boundary),title=None,level=0,
                        source='unresolved_bookmark_boundary',confidence=None,path=[]))
                continue
            found=candidates[0]
            start=positions[found]
            if (page,start)<previous:
                warnings.append(dict(type='marcador_fuera_de_orden',title=title,page=page))
                continue
            anchors.append(dict(page=page,start=start,title=title,level=level,source='pdf_bookmark_text_match',confidence='verified_title_on_page',path=outline_path))
            previous=(page,start+1)
    else:
        # Solo encabezados explícitos; el formato tipográfico por sí solo no demuestra un capítulo.
        pattern=re.compile(r'^(?:(?:chapter|cap[ií]tulo|part|parte)\s+(?:\d+|[IVXLCDM]+)\b[^\n]{0,150}|\d{1,2}(?:\.\d{1,2}){1,3}\.?\s+[A-Za-zÀ-ÿ][^\n]{3,140})$',re.I)
        for page in pages:
            for match in re.finditer(r'[^\n]+',page['text']):
                title=match.group().strip()
                if pattern.fullmatch(title):
                    number=re.match(r'(\d+(?:\.\d+)*)',title)
                    level=len(number[1].split('.')) if number else 1
                    anchors.append(dict(page=page['page'],start=match.start(),title=title,level=level,
                                        source='explicit_numbered_heading',confidence='review_required'))
        warnings.append(dict(type='sin_marcadores_pdf',detail='Los encabezados por patrón requieren revisión; no se usa el tamaño de letra como prueba.'))
    sections=[]
    parents=[]
    path_ids={}

    def create(title,level,source,confidence,path=None):
        while parents and parents[-1]['section_level']>=level:
            parents.pop()
        labels=path if path is not None else (parents[-1]['section_path'] if parents else [])+([title] if title else [])
        parent_id=path_ids.get(tuple(labels[:-1])) if path is not None else parents[-1]['section_id'] if parents else None
        chapter=next((label for label in labels if re.match(r'^(chapter|cap[ií]tulo|part|parte)\b|^(?:\d{1,2}|[IVXLCDM]+)[.)\s]+[A-Za-zÀ-ÿ]',label,re.I)),None)
        section=dict(section_id=f'{document_id}_s{len(sections)}',section_index=len(sections),
                     section_title=title,section_level=level,parent_section_id=parent_id,
                     section_path=labels,chapter_title=chapter,structure_source=source,structure_confidence=confidence,
                     page_spans=[],text='')
        sections.append(section)
        if labels:
            path_ids[tuple(labels)]=section['section_id']
        if level:
            parents.append(section)
    create(None,0,'unassigned',None)
    by_page={}
    for anchor in sorted(anchors,key=lambda a:(a['page'],a['start'])):
        by_page.setdefault(anchor['page'],[]).append(anchor)
    for page in pages:
        cursor=0
        for anchor in by_page.get(page['page'],[]):
            start=anchor['start']
            if start>cursor:
                body=page['text'][cursor:start]
                sections[-1]['page_spans'].append(dict(page=page['page'],page_label=page['page_label'],char_start=cursor,char_end=start,text=body))
                sections[-1]['text']+=body
            create(anchor['title'],anchor['level'],anchor['source'],anchor['confidence'],anchor.get('path'))
            cursor=start
        body=page['text'][cursor:]
        sections[-1]['page_spans'].append(dict(page=page['page'],page_label=page['page_label'],char_start=cursor,char_end=len(page['text']),text=body))
        sections[-1]['text']+=body
    for section in sections:
        spans=section['page_spans']
        section['page_start']=spans[0]['page'] if spans else None
        section['page_end']=spans[-1]['page'] if spans else None
    # Cada carácter extraído debe tener una ubicación única en una página física.
    for page in pages:
        spans=sorted((span for section in sections for span in section['page_spans'] if span['page']==page['page']),key=lambda s:s['char_start'])
        cursor=0
        for span in spans:
            if span['char_start']!=cursor or span['text']!=page['text'][span['char_start']:span['char_end']]:
                raise ValueError('Intervalo PDF incompleto o solapado')
            cursor=span['char_end']
        if cursor!=len(page['text']) or ''.join(s['text'] for s in spans)!=page['text']:
            raise ValueError('Pérdida de texto de página')
    thin=[p['page'] for p in pages if len(p['text'].split())<15]
    if thin:
        warnings.append(dict(type='paginas_con_poco_texto_revisar_graficos_u_OCR',pages=thin))
    return dict(pages=pages,total_pages=len(pages),sections=sections,total_sections=len(sections),
                extraction_order='native_pdf_text_order; complete page text preserved in page_spans',
                pdf_metadata=metadata,extraction_warnings=warnings,pdf_outline=toc,
                structure_status=('bookmarks' if not any(w['type'].startswith(('titulo_del_indice','marcador_')) for w in warnings) else 'partial_bookmarks')
                    if any(a['source']=='pdf_bookmark_text_match' for a in anchors) else
                    'heuristic_review_required' if any(a['source']=='explicit_numbered_heading' for a in anchors) else 'unavailable',
                extracted_text_sha256=hashlib.sha256(''.join(p['text'] for p in pages).encode('utf-8')).hexdigest())


def sources():
    official={r['relative_path']:r for r in read(ROOT/'data/metadata/official_reports_catalog.json',[])}
    found={}
    for path in sorted((ROOT/'data/raw').rglob('*.pdf')):
        relative=path.relative_to(ROOT).as_posix()
        entry=official.get(relative,{})
        found[relative]=dict(path=path,source=entry.get('source') or path.parent.name,
                             document=entry.get('title') or path.name,url=entry.get('url'))
    for entry in read(ROOT/'data/experiments/fuentes_catalogo/descargas.json',{}).values():
        if entry['formato']=='pdf':
            found[entry['archivo']]=dict(path=ROOT/entry['archivo'],source=entry['fuente'].get('editor'),
                document=entry['fuente']['titulo'],url=entry['fuente']['url'],original_catalog_record=entry['fuente'])
    return list(found.values())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--secciones-separadas',action='store_true',
                        help='Genera además archivos JSON por sección. Por defecto, un JSON por PDF.')
    args=parser.parse_args()
    entries=sources()
    results=[]
    errors=[]
    for entry in entries:
        path=entry['path']
        try:
            raw_hash=hashlib.sha256(path.read_bytes()).hexdigest()
            docid='pdf_'+raw_hash[:24]
            structure=extract_structure(path,docid)
            doc=dict(document_id=docid,document_type='pdf',document=entry['document'],title=entry['document'],
                     filename=path.name,source=entry['source'],document_path=path.relative_to(ROOT).as_posix(),
                     url=entry.get('url'),content_sha256=raw_hash,**structure)
            if entry.get('original_catalog_record'):
                doc['original_catalog_record']=entry['original_catalog_record']
            output=OUT/'documents'/(docid+'.json')
            prepare_sections(doc)
            save(output,doc)
            if args.secciones_separadas:
                write_sections(doc,OUT/'sections')
            results.append(dict(json_path=output.relative_to(ROOT).as_posix(),document_path=doc['document_path'],
                                sha256=hashlib.sha256(output.read_bytes()).hexdigest(),status=doc['structure_status'],
                                pages=doc['total_pages'],sections=doc['total_sections'],warnings=len(doc['extraction_warnings'])))
            print('OK',path.name,doc['total_pages'],'páginas',doc['total_sections'],'secciones',doc['structure_status'],flush=True)
        except (OSError,ValueError,RuntimeError) as error:
            errors.append(dict(document=str(path),error=str(error)))
            print('ERROR',path.name,str(error),flush=True)
    report=dict(input_documents=len(entries),documents=results,errors=errors,complete=not errors and len(results)==len(entries),
                structure_status=dict(Counter(r['status'] for r in results)))
    save(OUT/'resumen.json',report)
    print('PDF',len(results),'errores',len(errors),'estructura',report['structure_status'],flush=True)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    main()
