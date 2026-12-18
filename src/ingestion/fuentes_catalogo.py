"""Audita y descarga referencias de fuentes.json en una carpeta independiente."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import tempfile
import time
import zipfile
import requests
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

from src.ingestion.wikipedia_client import session

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'data/experiments/fuentes_catalogo'
INPUT = ROOT / 'data/incoming/fuentes.json'
ALTERNATIVES = {
    'https://repositorio.bde.es/bitstream/123456789/23063/1/05_Gobierno_corporativo.pdf':
        'https://www.bde.es/f/webbde/Secciones/Publicaciones/InformesBoletinesRevistas/'
        'InformesEstabilidadFinancera/06/Fic/05_Gobierno_corporativo.pdf',
}


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else default


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
    # Las exclusiones suelen permanecer iguales durante cientos de artículos.
    try:
        if path.read_bytes() == content:
            return
    except (FileNotFoundError, PermissionError):
        pass
    # Un temporal distinto por operación evita colisiones entre procesos.
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.'+path.name+'.',
                                         suffix='.tmp', delete=False) as stream:
            temp = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(7):
            try:
                temp.replace(path)
                return
            except PermissionError as error:
                if attempt == 6:
                    raise PermissionError(
                        f'No se pudo sustituir {path.name}: sigue bloqueado o sin permiso de escritura. '
                        'Cierra otras ejecuciones del descargador y los programas que bloqueen el archivo. '
                        'El JSON de destino anterior no se ha borrado.'
                    ) from error
                time.sleep(min(.1 * 2**attempt, 1))
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except PermissionError:
                # El bloqueo también puede impedir retirar el temporal; no ocultar
                # la excepción original ni tocar el JSON de destino.
                pass


def digest(body):
    return hashlib.sha256(body).hexdigest()


def urlkey(url):
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
        raise ValueError('URL no válida')
    return urlunsplit(('https', p.netloc.lower(), unquote(p.path).rstrip('/'), p.query, ''))


def wikikey(url):
    p = urlsplit(url)
    if p.hostname in ('en.wikipedia.org', 'es.wikipedia.org') and p.path.startswith('/wiki/'):
        return p.hostname[:2], unquote(p.path[6:]).replace('_', ' ').casefold()
    return None


def records(path=INPUT):
    doc = read(path)
    result = []
    for section in ('documentos', 'series'):
        for group, content in doc[section].items():
            for entry in content['enlaces']:
                result.append(dict(entry, grupo=group, tipo=section))
    return result


def existing():
    urls, wiki = {}, {}
    catalogs = [(ROOT / 'data/metadata/wikipedia_index.json', ROOT),
                (ROOT / 'data/experiments/historia/data/metadata/wikipedia_index.json',
                 ROOT / 'data/experiments/historia')]
    for catalog, root in catalogs:
        for entry in read(catalog, {}).values():
            path = root / entry.get('file', '__missing__')
            if not path.is_file():
                continue
            if entry.get('content_sha256') and digest(path.read_bytes()) != entry['content_sha256']:
                continue
            for key in ('url', 'permanent_url'):
                if entry.get(key):
                    urls[urlkey(entry[key])] = str(path.relative_to(ROOT))
                    if wikikey(entry[key]):
                        wiki[wikikey(entry[key])] = str(path.relative_to(ROOT))
    for entry in read(ROOT / 'data/metadata/official_reports_catalog.json', []):
        path = ROOT / entry.get('relative_path', '__missing__')
        if path.is_file() and entry.get('sha256') == digest(path.read_bytes()):
            urls[urlkey(entry['url'])] = str(path.relative_to(ROOT))
    for key, entry in read(WORK / 'descargas.json', {}).items():
        path = ROOT / entry['archivo']
        if path.is_file() and digest(path.read_bytes()) == entry['sha256']:
            urls[key] = entry['archivo']
    return urls, wiki


def plan(path=INPUT):
    urls, wiki = existing()
    essays = {re.sub(r'[^a-z0-9]', '', p.stem.split(' _ Federal')[0].casefold()):
              str(p.relative_to(ROOT)) for p in (ROOT / 'data/raw/federal_reserve').glob('*.pdf')}
    rows = []
    for entry in records(path):
        key = urlkey(entry['url'])
        local = urls.get(key) or wiki.get(wikikey(entry['url']))
        status = 'descargada' if local else 'pendiente'
        if not local and entry['grupo'] == 'web_federalreservehistory':
            local = essays.get(re.sub(r'[^a-z0-9]', '', entry['titulo'].casefold()))
            if local:
                status = 'ensayo_en_pdf_local'
        rows.append(dict(entry, estado=status, archivo_en_proyecto=local, clave=key))
    save(WORK / 'plan.json', rows)
    with (WORK / 'plan.csv').open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerow(['grupo', 'titulo', 'estado', 'url', 'archivo_en_proyecto'])
        for row in rows:
            writer.writerow([row[k] for k in ('grupo','titulo','estado','url','archivo_en_proyecto')])
    for group in dict.fromkeys(r['grupo'] for r in rows):
        selected = [r for r in rows if r['grupo'] == group]
        print(group, dict(Counter(r['estado'] for r in selected)), flush=True)
    print('Referencias', len(rows), 'URLs distintas', len({r['clave'] for r in rows}), flush=True)
    return rows


def wikipedia(client, entry):
    # La ruta actual usa directamente la estructura HTML + secciones de MediaWiki.
    from src.ingestion.wikipedia_structured import fetch
    lang, _ = wikikey(entry['url'])
    title = unquote(urlsplit(entry['url']).path[6:]).replace('_', ' ')
    doc=fetch(client,dict(language=lang,title=title,key=lang+':'+title))
    extra={key:doc.get(key) for key in ('language','title','page_id','revision_id','revision_timestamp',
                                       'url','permanent_url','license','document_type')}
    extra['page']=None
    return json.dumps(doc,ensure_ascii=False,indent=2).encode('utf-8'), 'json', extra


def validate_body(body, format):
    if not body:
        raise ValueError('Respuesta vacía')
    if format == 'pdf' and not body.lstrip().startswith(b'%PDF-'):
        raise ValueError('La URL no devolvió un PDF')
    if format == 'json':
        data = json.loads(body)
        if isinstance(data, dict) and ('error' in data or data.get('class') == 'error'):
            raise ValueError('La API devolvió un error')
    elif format in ('xlsx','zip'):
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP corrupto')
            if format == 'xlsx' and '[Content_Types].xml' not in archive.namelist():
                raise ValueError('El archivo no es XLSX')
    elif format == 'csv':
        text = body.decode('utf-8-sig')
        if len(text.splitlines()) < 2 or text.lstrip().lower().startswith(('<!doctype','<html')):
            raise ValueError('La respuesta no parece CSV')
    elif format == 'html':
        if b'<html' not in body.lower() and b'<!doctype html' not in body.lower():
            raise ValueError('La respuesta no parece HTML')


def download(group, path=INPUT):
    rows = [r for r in plan(path) if r['estado'] == 'pendiente' and (not group or r['grupo'] == group)]
    saved = read(WORK / 'descargas.json', {})
    errors = read(WORK / 'errores.json', {})
    hashes = {}
    for folder in (ROOT / 'data/raw', WORK / 'raw'):
        for file in folder.rglob('*'):
            if file.is_file() and file.suffix.lower() in ('.pdf','.txt','.xlsx','.csv','.json','.zip'):
                hashes.setdefault(digest(file.read_bytes()), str(file.relative_to(ROOT)))
    with session() as client:
        for row in rows:
            key = row['clave']
            if key in saved:
                p = ROOT / saved[key]['archivo']
                if p.is_file() and digest(p.read_bytes()) == saved[key]['sha256']:
                    errors.pop(key, None)
                    continue
            try:
                extra = {}
                if wikikey(row['url']):
                    body, format, extra = wikipedia(client, row)
                    # Resolver redirecciones contra la URL canónica ya existente.
                    _, known_wiki = existing()
                    canonical = (extra['language'], extra['title'].casefold())
                    local = known_wiki.get(canonical)
                    if local:
                        extra['checked_revision_id'] = extra.pop('revision_id')
                        extra.pop('revision_timestamp', None)
                        extra.pop('permanent_url', None)
                        extra['status'] = 'redirect_to_existing_local_article'
                else:
                    download_url = ALTERNATIVES.get(key, row['url'])
                    response = client.get(download_url, timeout=120)
                    response.raise_for_status()
                    body = response.content
                    format = 'html' if row['grupo'] == 'web_federalreservehistory' else row['formato']
                    if format == 'csv' and body.startswith(b'PK'):
                        format = 'zip'
                    extra['resolved_url'] = response.url
                    local = None
                validate_body(body, format)
                sha = digest(body)
                local = local or hashes.get(sha)
                if not local:
                    safe_group = re.sub(r'[^a-z0-9_]', '_', row['grupo'])
                    dest = WORK / 'raw' / safe_group / (digest(key.encode())[:20] + '.' + format)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists() and digest(dest.read_bytes()) != sha:
                        raise ValueError('El destino ya contiene otra versión. No se sobrescribe')
                    dest.write_bytes(body)
                    local = str(dest.relative_to(ROOT))
                actual_sha = digest((ROOT / local).read_bytes())
                if format == 'zip':
                    members = []
                    with zipfile.ZipFile(io.BytesIO(body)) as archive:
                        for item in archive.infolist():
                            if item.is_dir() or not item.filename.lower().endswith('.csv'):
                                continue
                            content = archive.read(item)
                            member_sha = digest(content)
                            member_local = hashes.get(member_sha)
                            if not member_local:
                                member = WORK / 'raw' / 'csv_archives' / (member_sha + '.csv')
                                member.parent.mkdir(parents=True, exist_ok=True)
                                member.write_bytes(content)
                                member_local = str(member.relative_to(ROOT))
                                hashes[member_sha] = member_local
                            members.append(dict(nombre_en_zip=item.filename, archivo=member_local, sha256=member_sha))
                    extra['miembros_csv'] = members
                saved[key] = dict(fuente=row, archivo=local, sha256=actual_sha,
                                  formato=format, registrado_utc=datetime.now(timezone.utc).isoformat(), **extra)
                hashes[actual_sha] = local
                errors.pop(key, None)
                save(WORK / 'descargas.json', saved)
                print('OK', row['titulo'], '→', local, flush=True)
            except (requests.RequestException, ValueError, KeyError, IndexError, zipfile.BadZipFile) as err:
                errors[key] = dict(grupo=row['grupo'], titulo=row['titulo'], error=str(err)[:700])
                print('PENDIENTE', row['titulo'], str(err)[:180], flush=True)
            finally:
                save(WORK / 'errores.json', errors)
            time.sleep(.8)
    plan(path)
    print('Errores pendientes', len(errors), '· Descargas verificadas', len(saved))


def register_pdf(url, path, source=INPUT):
    key = urlkey(url)
    row = next((r for r in records(source) if urlkey(r['url']) == key and r['formato'] == 'pdf'), None)
    if row is None:
        raise ValueError('La URL no corresponde a un PDF del catálogo')
    body = path.read_bytes()
    validate_body(body, 'pdf')
    sha = digest(body)
    dest = WORK / 'raw/pdf' / (digest(key.encode())[:20] + '.pdf')
    if dest.exists() and digest(dest.read_bytes()) != sha:
        raise ValueError('Existe otra versión del documento en el destino')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    saved = read(WORK / 'descargas.json', {})
    saved[key] = dict(fuente=row, archivo=str(dest.relative_to(ROOT)), sha256=sha,
                      formato='pdf', metodo='archivo_aportado_por_usuario',
                      archivo_importado=path.name,
                      registrado_utc=datetime.now(timezone.utc).isoformat())
    save(WORK / 'descargas.json', saved)
    errors = read(WORK / 'errores.json', {})
    errors.pop(key, None)
    save(WORK / 'errores.json', errors)
    print('PDF registrado. Comprueba que título y edición corresponden al catálogo.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion', choices=('auditar','descargar','registrar-pdf'))
    parser.add_argument('--grupo')
    parser.add_argument('--archivo', type=Path, default=INPUT)
    parser.add_argument('--url')
    parser.add_argument('--archivo-local', type=Path)
    args = parser.parse_args()
    if args.grupo and args.grupo not in {r['grupo'] for r in records(args.archivo)}:
        parser.error('Grupo desconocido')
    if args.accion == 'registrar-pdf':
        if not args.url or not args.archivo_local:
            parser.error('registrar-pdf requiere --url y --archivo-local')
        register_pdf(args.url, args.archivo_local, args.archivo)
    elif args.accion == 'auditar':
        plan(args.archivo)
    else:
        download(args.grupo, args.archivo)


if __name__ == '__main__':
    main()
