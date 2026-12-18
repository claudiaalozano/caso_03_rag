"""Extrae documentos descargados a JSON. No crea chunks ni vectores."""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from src.ingestion import fuentes_catalogo as catalog
from src.preprocessing import extract_wikipedia_json as wiki
from src.preprocessing.pdf_structure import extract_structure
from src.preprocessing.document_sections import prepare_sections

ROOT = catalog.ROOT
OUT = catalog.WORK / 'json'


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


class MainText(HTMLParser):
    """Recoge el texto visible de main, con párrafos y niveles de encabezado."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = 0
        self.skip = 0
        self.stack = []
        self.buffer = []
        self.blocks = []
        self.level = 0

    def flush(self):
        text = ' '.join(''.join(self.buffer).split())
        if text:
            self.blocks.append((self.level, text))
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.active += 1
        if not self.active:
            return
        excluded = tag in {'script','style','noscript','nav','footer','button','svg','iframe'}
        modal = 'modal' in dict(attrs).get('class','').split()
        self.stack.append((tag, excluded or modal)) if tag not in {'br','hr','img','input','meta','link','source','wbr'} else None
        if excluded or modal:
            self.skip += 1
        if self.skip:
            return
        if re.fullmatch('h[1-6]', tag):
            self.flush()
            self.level = int(tag[1])
        elif tag in {'p','div','li','ul','ol','section','blockquote','figure','figcaption','br','hr','td','th','tr'}:
            self.flush()

    def handle_endtag(self, tag):
        if not self.active:
            return
        if not self.skip:
            if re.fullmatch('h[1-6]',tag):
                self.flush()
                self.level = 0
            elif tag in {'p','div','li','ul','ol','section','blockquote','figure','figcaption','main','td','th','tr'}:
                self.flush()
        found = next((i for i in range(len(self.stack)-1,-1,-1) if self.stack[i][0]==tag),None)
        if found is not None:
            self.skip -= sum(flag for _,flag in self.stack[found:])
            del self.stack[found:]
        if tag == 'main':
            self.active -= 1

    def handle_data(self, text):
        if self.active and not self.skip:
            self.buffer.append(text)


def html_sections(body, docid):
    parser = MainText()
    parser.feed(body.decode('utf-8-sig'))
    parser.flush()
    if not parser.blocks:
        raise ValueError('HTML sin contenido main recuperable')
    sections = []
    parents = []
    for level, text in parser.blocks:
        if level or not sections:
            while parents and parents[-1]['section_level'] >= level:
                parents.pop()
            section = dict(section_id=f'{docid}_s{len(sections)}', section_index=len(sections),
                           section_title=text if level else None, section_level=level,
                           parent_section_id=parents[-1]['section_id'] if parents else None,
                           page=None, raw_heading=text+'\n\n' if level else '', text='')
            sections.append(section)
            if level:
                parents.append(section)
        if not level:
            sections[-1]['text'] += text+'\n\n'
    return sections


def extract_record(entry):
    relative = Path(entry['archivo'])
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError('Ruta fuera del proyecto')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry['sha256']:
        raise ValueError('SHA-256 del archivo original incorrecto')
    source = entry['fuente']
    document_id = 'catalog_' + entry['sha256'][:24]
    meta = dict(document_id=document_id, document=entry.get('title') or source['titulo'],
                title=entry.get('title') or source['titulo'], source=source.get('editor'),
                document_path=relative.as_posix(), language=entry.get('language') or source.get('idioma'),
                url=source['url'], resolved_url=entry.get('resolved_url'),
                permanent_url=entry.get('permanent_url'), revision_id=entry.get('revision_id'),
                revision_timestamp=entry.get('revision_timestamp'), page_id=entry.get('page_id'),
                downloaded_at_utc=entry.get('registrado_utc'),
                publication_date_reported=source.get('fecha_publicacion'),
                license=entry.get('license'), content_sha256=entry['sha256'],
                page=None, original_catalog_record=source)
    warnings = []
    kind = entry['formato']
    if kind == 'json' and entry.get('document_type')=='wikipedia':
        structured=json.loads(raw)
        if (structured['revision_id']!=meta['revision_id'] or structured['page_id']!=meta['page_id']
                or structured['permanent_url']!=meta['permanent_url']):
            raise ValueError('JSON API sin correspondencia de revisión o artículo')
        meta={**structured,**meta}
        meta['document_id']=structured['document_id']
        meta['document_type']='wikipedia'
        meta['characters']=sum(len(s['text']) for s in meta['sections'])
    elif kind == 'txt':
        if not meta['revision_id'] or not meta['permanent_url']:
            raise ValueError('Copia local reutilizada sin revisión nueva verificable. Usar su JSON original')
        meta['document_id'] = document_id = f"wiki_{meta['language']}_{meta['page_id']}_r{meta['revision_id']}"
        article = wiki.read_article(path, ROOT)
        headings = article.headings if article.headings else wiki.plain_headings(article.lines)
        sections = wiki.make_sections(article.lines, headings, document_id)
        text = ''.join(s['raw_heading']+s['text'] for s in sections)
        if sha(text) != entry['sha256']:
            raise ValueError('No se puede reconstruir el TXT original')
        meta.update(document_type='wikipedia', sections=sections, total_sections=len(sections),
                    characters=len(text), heading_format='wiki' if article.headings else 'plain')
    elif kind == 'pdf':
        structure=extract_structure(path,document_id)
        meta.update(document_type='pdf',**structure)
        warnings.extend(structure['extraction_warnings'])
        meta['characters']=sum(len(p['text']) for p in meta['pages'])
    elif kind == 'html':
        sections = html_sections(raw,document_id)
        text = ''.join(s['raw_heading']+s['text'] for s in sections)
        meta.update(document_type='html',sections=sections,total_sections=len(sections),
                    text_sha256=sha(text),characters=len(text),
                    extraction_note='Texto visible de main. Espacios normalizados. Se conserva el HTML original.')
    else:
        raise ValueError('El registro no es un documento')
    meta['extraction_warnings'] = warnings
    return prepare_sections(meta)


def run(group=None):
    registry = catalog.read(catalog.WORK/'descargas.json',{})
    entries = [r for r in registry.values() if r['fuente']['tipo']=='documentos'
               and (not group or r['fuente']['grupo']==group)]
    if not entries:
        raise ValueError('No hay documentos para ese grupo')
    result = dict(input_records=len(entries), generated=0, errors=[],warnings=[], json_files=[])
    texts = {}
    for entry in entries:
        try:
            doc = extract_record(entry)
            folder = re.sub('[^a-z0-9_]','_',entry['fuente']['grupo'])
            target = OUT / folder / (doc['document_id']+'.json')
            catalog.save(target,doc)
            loaded = catalog.read(target)
            if loaded != doc:
                raise ValueError('El JSON leído no coincide con la extracción')
            result['generated'] += 1
            result['json_files'].append(target.relative_to(ROOT).as_posix())
            if doc['extraction_warnings']:
                result['warnings'].append(dict(document=doc['document'],warnings=doc['extraction_warnings']))
            content = ''.join(p['text'] for p in doc['pages']) if 'pages' in doc else ''.join(
                s['raw_heading']+s['text'] for s in doc['sections'])
            texts.setdefault(sha(content),[]).append(doc['document_path'])
            print('OK',doc['document'],flush=True)
        except (OSError,ValueError,RuntimeError,KeyError) as err:
            result['errors'].append(dict(file=entry['archivo'],error=str(err)))
            print('REVISAR',entry['archivo'],str(err),flush=True)
    result['duplicates'] = [paths for paths in texts.values() if len(paths)>1]
    report = catalog.WORK / ('extraccion_'+(group or 'documentos')+'.json')
    catalog.save(report,result)
    print('Entradas',result['input_records'],'JSON',result['generated'],
          'errores',len(result['errors']),'avisos',len(result['warnings']),
          'grupos de duplicados',len(result['duplicates']),flush=True)
    return 1 if result['errors'] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grupo',choices=('wikipedia_en','wikipedia_es','pdf','web_federalreservehistory'))
    args = parser.parse_args()
    raise SystemExit(run(args.grupo))


if __name__ == '__main__':
    main()
