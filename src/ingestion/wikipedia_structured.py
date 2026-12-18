"""Extrae un JSON por artículo con sus secciones dentro y un TXT consolidado."""
import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import unicodedata
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import ROOT
from src.ingestion.fuentes_catalogo import read, save
from src.preprocessing.extract_wikipedia_json import read_article, make_sections, plain_headings
from src.preprocessing.document_sections import write_sections, prepare_sections

OUT = ROOT / 'data/processed/structured/wikipedia'
EXCLUDED = {'references', 'notes', 'footnotes', 'notes and references', 'references and notes',
            'bibliography', 'further reading', 'external links', 'see also', 'sources',
            'referencias', 'notas', 'notas y referencias', 'bibliografia', 'enlaces externos', 'vease tambien',
            'citations','cited sources','references and bibliography','references and further reading',
            'citas','notas al pie','referencias y notas','referencias bibliograficas','fuentes y bibliografia'}


class ExcludedPage(ValueError):
    def __init__(self,reason,entry,parsed=None):
        super().__init__(reason)
        parsed=parsed or {}
        revision=parsed.get('revid')
        self.record=dict(reason=reason,requested_title=entry['title'],language=entry['language'],
                         title=parsed.get('title'),page_id=parsed.get('pageid'),revision_id=revision,
                         permanent_url=f"https://{entry['language']}.wikipedia.org/w/index.php?oldid={revision}" if revision else entry.get('url'))


def normalized(text):
    value = unicodedata.normalize('NFKD', text).lower()
    return ' '.join(''.join(c for c in value if not unicodedata.combining(c)).split())


class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []


class DOM(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {'img','br','hr','input','meta','link','source','wbr','area','embed','param','track','col'}:
            self.stack.append(node)
    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break
    def handle_data(self, text):
        self.stack[-1].children.append(text)


def visible_events(node):
    if isinstance(node, str):
        yield ('text', node)
        return
    classes = set(node.attrs.get('class', '').split())
    if node.tag=='math' and node.attrs.get('alttext'):
        yield ('text',node.attrs['alttext'])
        return
    if (node.tag in {'script','style','noscript','img','figure','figcaption','nav','audio','video','svg','annotation'}
            or node.attrs.get('href','').startswith(('/wiki/File:','/wiki/Archivo:','/wiki/Image:'))
            or classes.intersection({'reference','references','reflist','mw-references-wrap','mw-editsection',
                                     'navbox','vertical-navbox','sidebar','metadata','toc','thumb','gallery',
                                     'hatnote','sistersitebox','noprint','mw-empty-elt','catlinks'})
            or node.attrs.get('role') == 'navigation'):
        return
    if re.fullmatch('h[1-6]', node.tag):
        text = ''.join(v for kind,v in (event for child in node.children for event in visible_events(child)) if kind == 'text')
        anchor = node.attrs.get('id')
        if not anchor:
            anchor = next((child.attrs['id'] for child in node.children if isinstance(child,Node) and child.attrs.get('id')), None)
        yield ('heading', (int(node.tag[1]), ' '.join(text.split()), anchor))
        return
    block = node.tag in {'p','div','li','ul','ol','blockquote','br','hr','tr','table','dl','dt','dd','section'}
    if block:
        yield ('break', '\n\n')
    for child in node.children:
        yield from visible_events(child)
    if node.tag in {'td','th'}:
        yield ('text', ' | ')
    if block:
        yield ('break', '\n\n')


def clean_sections(html, api_sections, docid, permanent_url):
    parser = DOM()
    parser.feed(html)
    api_by_anchor = {s['anchor']:s for s in api_sections}
    sections, parents, excluded = [], [], []
    skip_level = None
    buffer = []

    def create(title, level, anchor, api):
        while parents and parents[-1]['section_level'] >= level:
            parents.pop()
        index = int(api['index']) if str(api.get('index','')).isdigit() else len(sections)
        key = anchor or 'intro'
        sid = docid + '_s' + hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]
        path = (parents[-1]['section_path'] if parents else []) + ([title] if title else [])
        section = dict(section_id=sid,section_index=index,api_section_index=api.get('index','0'),
                       section_title=title,section_level=level,parent_section_id=parents[-1]['section_id'] if parents else None,
                       section_path=path,section_anchor=anchor,page=None,raw_heading='',text='',
                       section_url=permanent_url+('#'+quote(anchor,safe=':_-.') if anchor else ''))
        sections.append(section)
        if level:
            parents.append(section)

    def flush():
        if sections and skip_level is None:
            text = ''.join(buffer)
            text = '\n\n'.join(' '.join(p.split()) for p in re.split(r'\n\s*\n',text) if p.strip())
            sections[-1]['text'] += text
        buffer.clear()

    create(None,0,None,{})
    for kind,value in visible_events(parser.root):
        if kind == 'heading':
            flush()
            level,title,anchor = value
            if skip_level is not None and level > skip_level:
                continue
            skip_level = None
            if normalized(title) in EXCLUDED:
                skip_level = level
                excluded.append(dict(title=title,anchor=anchor,reason='references_or_navigation'))
                continue
            api = api_by_anchor.get(anchor)
            if api is None:
                raise ValueError('Encabezado sin correspondencia en la API: '+title)
            create(title,level,anchor,api)
        elif skip_level is None:
            buffer.append(value)
    flush()
    if not any(s['text'].strip() for s in sections):
        raise ValueError('Artículo sin contenido después de filtrar')
    if len({s['section_id'] for s in sections})!=len(sections):
        raise ValueError('Colisión de identificadores de sección: revisar el ancla de introducción')
    return sections, excluded


def inventory():
    found = {}
    indexes = ((ROOT/'data/metadata/wikipedia_index.json',ROOT),
               (ROOT/'data/experiments/historia/data/metadata/wikipedia_index.json',ROOT/'data/experiments/historia'))
    candidates=[]
    for path, base in indexes:
        for row in read(path,{}).values():
            candidates.append((row,base/row['file']))
    for row in read(ROOT/'data/experiments/fuentes_catalogo/descargas.json',{}).values():
        if row['fuente']['grupo'].startswith('wikipedia'):
            candidates.append((dict(row,title=row.get('title') or row['fuente']['titulo']),ROOT/row['archivo']))
    for row,path in candidates:
        if not path.is_file():
            raise FileNotFoundError(path)
        lang = row.get('language') or 'en'
        key = lang+':'+str(row['page_id'])
        entry = dict(key=key,language=lang,title=row['title'],page_id=row['page_id'],
                     revision_id=row.get('revision_id'),url=row.get('url') or row.get('fuente',{}).get('url'),
                     permanent_url=row.get('permanent_url'),local_path=path.relative_to(ROOT).as_posix(),
                     local_format='json' if path.suffix=='.json' else 'txt')
        found.setdefault(key,entry)
    known={entry['local_path'] for entry in found.values()}
    for path in (ROOT/'data/raw/wikipedia').rglob('*.txt'):
        relative=path.relative_to(ROOT).as_posix()
        if relative in known:
            continue
        title=normalized(path.stem.replace('_',' '))
        candidates=[entry for entry in found.values() if normalized(entry['title'])==title and entry['local_format']=='txt']
        orphan=read_article(path,ROOT)
        matches=[entry for entry in candidates if read_article(ROOT/entry['local_path'],ROOT).plain_sha256==orphan.plain_sha256]
        if not matches:
            raise ValueError('TXT de Wikipedia sin ficha ni equivalencia verificable: '+relative)
        matches[0].setdefault('equivalent_local_copies',[]).append(dict(path=relative,matched_snapshot_revision=matches[0]['revision_id']))
    return sorted(found.values(),key=lambda d:(d['language'],d['title'].casefold()))


def fetch(client, entry):
    lang=entry['language']
    response=client.get(f'https://{lang}.wikipedia.org/w/api.php',params=dict(
        action='parse',page=entry['title'],redirects=1,prop='text|sections|revid|displaytitle|properties',
        format='json',formatversion=2,disableeditsection=1,disabletoc=1),timeout=45)
    response.raise_for_status()
    body=response.json()
    if body.get('error'):
        if body['error'].get('code') in ('missingtitle','invalidtitle','nosuchpageid'):
            raise ExcludedPage(body['error']['code'],entry)
        raise ValueError(str(body['error']))
    parsed=body['parse']
    properties=parsed.get('properties') or {}
    disambiguation=('disambiguation' in properties) if isinstance(properties,dict) else any(isinstance(p,dict) and p.get('name')=='disambiguation' for p in properties)
    if disambiguation:
        raise ExcludedPage('Página de desambiguación',entry,parsed)
    if not parsed.get('pageid') or not parsed.get('revid'):
        raise ValueError('La API no proporcionó identificadores')
    docid=f"wiki_{lang}_{parsed['pageid']}_r{parsed['revid']}"
    permanent=f"https://{lang}.wikipedia.org/w/index.php?oldid={parsed['revid']}"
    sections,excluded=clean_sections(parsed['text'],parsed['sections'],docid,permanent)
    if any(normalized(s['section_title'] or '') in {'disambiguation','desambiguacion'} for s in sections):
        raise ValueError('Posible desambiguación; revisar')
    title=parsed['title']
    return dict(document_id=docid,document_type='wikipedia',document=title,title=title,
                source='English Wikipedia' if lang=='en' else 'Wikipedia en español',language=lang,
                requested_title=entry['title'],inventory_key=entry['key'],page_id=parsed['pageid'],
                redirected_from=entry['title'] if entry['title']!=title else None,
                revision_id=parsed['revid'],revision_timestamp=None,page=None,document_path=permanent,
                url=f'https://{lang}.wikipedia.org/wiki/'+quote(title.replace(' ','_')),
                permanent_url=permanent,downloaded_at_utc=datetime.now(timezone.utc).isoformat(),
                sections=sections,total_sections=len(sections),excluded_sections=excluded,
                extraction_method='MediaWiki action=parse; section anchors and API hierarchy',
                source_html_sha256=hashlib.sha256(parsed['text'].encode('utf-8')).hexdigest(),
                license='Véanse las condiciones de licencia de Wikipedia')


def export_txt(entries, state, output, exclusions=None):
    """Un solo TXT con todos los artículos actuales, identificando copias locales."""
    output.parent.mkdir(parents=True,exist_ok=True)
    temporary=output.with_suffix('.tmp')
    api_count=0
    with temporary.open('w',encoding='utf-8',newline='\n') as stream:
        for entry in entries:
            if entry['key'] in (exclusions or {}):
                excluded=exclusions[entry['key']]
                stream.write('='*80+'\n'+entry['title']+'\n'+str(excluded.get('permanent_url') or entry.get('url') or '')+'\nExcluido de la evidencia histórica: '+excluded['reason']+'\n\n')
                continue
            cached=state.get(entry['key'],{})
            path=ROOT/cached.get('json_path','__missing__')
            if path.is_file() and cached.get('sha256')==hashlib.sha256(path.read_bytes()).hexdigest():
                doc=read(path)
                sections=doc['sections']; provenance=doc['permanent_url']; status='JSON de la API estructurada'
                api_count+=1
            elif entry.get('local_format')=='json':
                doc=read(ROOT/entry['local_path'])
                sections=doc['sections']; provenance=doc['permanent_url']; status='JSON API del catálogo'
            else:
                article=read_article(ROOT/entry['local_path'],ROOT)
                sections=make_sections(article.lines,article.headings or plain_headings(article.lines),entry['key'])
                provenance=entry.get('permanent_url') or entry.get('url') or entry['local_path']
                status='Copia local actual; estructura de API pendiente'
            stream.write('='*80+'\n'+entry['title']+'\nIdioma: '+entry['language']+'\n'+str(provenance)+'\n'+status+'\n\n')
            if entry.get('equivalent_local_copies'):
                stream.write('Copias locales equivalentes del snapshot anterior: '+json.dumps(entry['equivalent_local_copies'],ensure_ascii=False)+'\n\n')
            skip_level=None
            for section in sections:
                level=section.get('section_level')
                title=section.get('section_title') or ''
                if normalized(title) in EXCLUDED:
                    skip_level=level
                    continue
                if skip_level is not None and level is not None and level>skip_level:
                    continue
                skip_level=None
                if title:
                    heading=' › '.join(section.get('section_path') or [title])
                    stream.write(heading+'\n'+'-'*len(heading)+'\n')
                stream.write(section['text']+'\n\n')
    temporary.replace(output)
    return api_count


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--descargar',action='store_true',help='Descarga/reanuda los JSON usando la API oficial')
    parser.add_argument('--limit',type=int,help='Máximo de artículos consultados en esta ejecución')
    parser.add_argument('--actualizar',action='store_true',help='Vuelve a consultar las revisiones actuales, también las ya descargadas')
    output_mode=parser.add_mutually_exclusive_group()
    output_mode.add_argument('--solo-articulos',dest='solo_articulos',action='store_true',
                             help='Un JSON por artículo con sus secciones dentro (predeterminado)')
    output_mode.add_argument('--secciones-separadas',dest='solo_articulos',action='store_false',
                             help='Genera además archivos JSON independientes por sección')
    parser.set_defaults(solo_articulos=True)
    parser.add_argument('--workers',type=int,default=3,help='Peticiones simultáneas, entre 1 y 4')
    args=parser.parse_args()
    if not 1<=args.workers<=4:
        parser.error('--workers debe estar entre 1 y 4')
    if args.limit is not None and args.limit<1:
        parser.error('--limit debe ser positivo')
    entries=inventory()
    print('Inventario:',len(entries),'artículos',flush=True)
    save(OUT/'inventario.json',entries)
    state=read(OUT/'estado.json',{})
    exclusions=read(OUT/'exclusiones.json',{})
    errors=read(OUT/'resumen.json',{}).get('errors',{})
    changed_paths=set()
    if args.descargar or args.actualizar:
        pending=[]
        for entry in entries:
            if entry['key'] in exclusions and not args.actualizar:
                continue
            cached=state.get(entry['key'],{})
            path=ROOT/cached.get('json_path','__missing__')
            valid=path.is_file() and cached.get('sha256')==hashlib.sha256(path.read_bytes()).hexdigest()
            if valid:
                document=read(path)
                valid=not any(normalized(section.get('section_title') or '') in EXCLUDED for section in document['sections'])
            if args.actualizar:
                valid=False
            if entry['key'] in errors:
                valid=False
            if not valid:
                pending.append(entry)
        if args.limit is not None:
            pending=pending[:args.limit]

        def download(entry):
            with requests.Session() as client:
                client.headers['User-Agent']='EconomicHistoryAI/1.0 (educational research; section extraction)'
                client.mount('https://',HTTPAdapter(max_retries=Retry(total=2,backoff_factor=1,status_forcelist=(429,500,502,503,504))))
                return fetch(client,entry)

        print('Peticiones pendientes:',len(pending),'conexiones:',args.workers,flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            jobs={pool.submit(download,entry):entry for entry in pending}
            try:
                for index,job in enumerate(as_completed(jobs),1):
                    entry=jobs[job]
                    try:
                        doc=job.result()
                        prepare_sections(doc)
                        path=OUT/'documents'/(doc['document_id']+'.json')
                        previous=read(path,{})
                        doc['requested_titles']=sorted(set(previous.get('requested_titles',[])+[entry['title']]))
                        save(path,doc)
                        relative=path.relative_to(ROOT).as_posix()
                        changed_paths.add(relative)
                        fingerprint=hashlib.sha256(path.read_bytes()).hexdigest()
                        for cached in state.values():
                            if cached['json_path']==relative:
                                cached['sha256']=fingerprint
                        state[entry['key']]=dict(json_path=relative,sha256=fingerprint)
                        errors.pop(entry['key'],None)
                        exclusions.pop(entry['key'],None)
                        save(OUT/'exclusiones.json',exclusions)
                        save(OUT/'estado.json',state)
                        print(index,'/',len(pending),'OK',doc['title'],flush=True)
                    except ExcludedPage as error:
                        exclusions[entry['key']]=error.record
                        errors.pop(entry['key'],None)
                        state.pop(entry['key'],None)
                        save(OUT/'estado.json',state)
                        save(OUT/'exclusiones.json',exclusions)
                        print(index,'EXCLUIDO',entry['title'],str(error),flush=True)
                    except (requests.RequestException,ValueError,KeyError) as error:
                        errors[entry['key']]=dict(title=entry['title'],error=str(error))
                        print(index,'ERROR',entry['title'],type(error).__name__,flush=True)
            except BaseException:
                for job in jobs:
                    job.cancel()
                raise
    # Actualizar también los JSON ya descargados sin volver a consultar la API.
    fingerprints={}
    for cached in state.values():
        relative=cached['json_path']
        if relative not in fingerprints:
            path=ROOT/relative
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=cached['sha256']:
                continue
            document=read(path)
            if ('section_number_source' in document or
                    any('section_number' in section for section in document['sections'])):
                save(path,prepare_sections(document))
                changed_paths.add(relative)
            fingerprints[relative]=hashlib.sha256(path.read_bytes()).hexdigest()
        cached['sha256']=fingerprints[relative]
    save(OUT/'estado.json',state)
    count=export_txt(entries,state,OUT/'wikipedia_completo.txt',exclusions)
    section_files=0
    distinct={row['json_path']:row for row in state.values()}
    for relative,cached in ([] if args.solo_articulos else distinct.items()):
        path=ROOT/relative
        if path.is_file() and cached['sha256']==hashlib.sha256(path.read_bytes()).hexdigest():
            document=read(path)
            section_dir=OUT/'sections'/document['document_id']
            names={p.stem for p in section_dir.glob('*.json')}
            expected={s['section_id'] for s in document['sections']}
            if relative in changed_paths or names!=expected:
                write_sections(document,OUT/'sections')
            section_files+=len(document['sections'])
    excluded_count=sum(entry['key'] in exclusions for entry in entries)
    report=dict(articles=len(entries),api_documents=count,excluded=excluded_count,section_json_files=section_files,
                pending=len(entries)-count-excluded_count,errors=errors,complete=count+excluded_count==len(entries) and not errors)
    save(OUT/'resumen.json',report)
    print(json.dumps(report,ensure_ascii=False),flush=True)
    print(OUT/'wikipedia_completo.txt',flush=True)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    main()
