"""Materializa un JSON independiente por sección conservando la procedencia."""
import json
import re


def write_sections(document, folder):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',document['document_id']):
        raise ValueError('Identificador de documento no válido para archivos de sección')
    target=folder/document['document_id']
    target.mkdir(parents=True,exist_ok=True)
    common={k:v for k,v in document.items() if k not in ('sections','pages','pdf_outline','total_sections',
                                                       'total_pages','extraction_warnings','excluded_sections')}
    for section in document['sections']:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',section['section_id']):
            raise ValueError('Identificador de sección no válido')
        value=dict(common,**section)
        if document['document_type']=='pdf':
            pages=sorted({span['page'] for span in section['page_spans']})
            value['page']=pages[0] if len(pages)==1 else None
            value['page_start']=pages[0] if pages else None
            value['page_end']=pages[-1] if pages else None
        content=json.dumps(value,ensure_ascii=False,indent=2)+'\n'
        path=target/(section['section_id']+'.json')
        if not path.exists() or path.read_text(encoding='utf-8')!=content:
            temporary=path.with_suffix('.tmp')
            temporary.write_text(content,encoding='utf-8')
            temporary.replace(path)
    expected={s['section_id'] for s in document['sections']}
    for path in target.glob('*.json'):
        if path.stem not in expected and json.loads(path.read_text(encoding='utf-8')).get('document_id')==document['document_id']:
            path.unlink()
    return len(document['sections'])
