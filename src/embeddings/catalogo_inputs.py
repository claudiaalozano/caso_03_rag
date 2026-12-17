"""Lectura validada de chunks del catálogo, independiente del modelo."""
import json
from src.ingestion import fuentes_catalogo as catalog
from src.chunking.create_fuentes_catalogo_chunks import OUTPUT


def read_chunks(path):
    with path.open(encoding='utf-8') as stream:
        yield from map(json.loads,stream)


def prepare(path=OUTPUT):
    report=catalog.read(path.with_name('resumen.json'))
    if catalog.digest(path.read_bytes()) != report['output_sha256']:
        raise ValueError('Los chunks han cambiado desde su validación')
    for source_path,sha in report['input_sha256'].items():
        if catalog.digest((catalog.ROOT/source_path).read_bytes()) != sha:
            raise ValueError('Cambió el JSON original: '+source_path)
    rows=[]
    ids=set()
    for source in read_chunks(path):
        text=source.pop('text')
        cid=source['chunk_id']
        if cid in ids or not text.strip():
            raise ValueError('ID duplicado o texto vacío: '+cid)
        ids.add(cid)
        for origin in [source,*source['additional_sources']]:
            kind=origin['document_type']
            if kind=='pdf':
                if type(origin['page']) is not int or origin['page']<1:
                    raise ValueError('Página PDF incorrecta')
            elif origin['page'] is not None:
                raise ValueError('Una fuente web no debe tener página física')
            if kind=='wikipedia' and not all(origin[k] for k in ('page_id','revision_id','permanent_url')):
                raise ValueError('Procedencia Wikipedia incompleta')
        context = f"Source: {source['source']}. " if source.get('source') else ''
        context += f"Document: {source['document']}. "
        if source['page'] is not None:
            context += f"Page: {source['page']}. "
        if source['section_path']:
            context += 'Section: '+' > '.join(source['section_path'])+'. '
        rows.append(dict(id=cid+'_s0',text=text,prefix=context,
                         metadata=dict(source,original_chunk_id=cid,segment_index=0)))
    if len(rows)!=report['unique_chunks']:
        raise ValueError('Recuento de chunks incorrecto')
    return rows


