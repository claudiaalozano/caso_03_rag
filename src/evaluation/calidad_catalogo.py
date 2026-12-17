"""Piloto de respuestas reales por Flask, con trazas y consumo de Anthropic.

Sin --ejecutar solo muestra el plan. No puntúa automáticamente la fidelidad:
las respuestas y los pasajes deben revisarse antes de asignar una clasificación.
"""
import argparse
import copy
import hashlib
import json
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from src import rag_documental as rag
from src.api.main import app
from src.evaluation.inspect_rag import select_build


CASES = (
    dict(id='factual', question='¿Qué dos instituciones financieras internacionales se crearon en los Acuerdos de Bretton Woods de 1944?',
         review='Comprobar ambas instituciones, fecha y citas.'),
    dict(id='petroleo', question='¿Por qué la crisis del petróleo de 1973 generó inflación y frenó la actividad?',
         review='Comprobar los dos efectos y sus mecanismos causales, sin confundir 1973 y 1979.'),
    dict(id='versalles', question='¿Qué consecuencias económicas tuvo el Tratado de Versalles para Alemania?',
         review='Comprobar consecuencias, periodos y atribución; no convertir contribuciones en causas únicas.'),
    dict(id='covid', question='¿Cómo afectó económicamente la pandemia de COVID-19 a Estados Unidos?',
         review='Valorar cobertura de distintos efectos disponibles, país, fechas y unidades.'),
    dict(id='comparacion', question='Compara las causas, el contagio internacional y las respuestas estatales entre la Gran Depresión y la Gran Recesión.',
         review='Revisar las seis partes: tres dimensiones para cada crisis, con evidencias diferenciadas.'),
    dict(id='numerica', question='¿Cuál es el PIB de Malasia?',
         review='Cotejar último año disponible, indicador nominal, valor y unidad con la evidencia de DuckDB.'),
    dict(id='negativa', question='¿Qué tiempo hace hoy?',
         review='Debe rechazar la consulta ajena al corpus sin llamar a Claude.'),
)

STAGES = ('retrieve_multi_query', 'rerank', 'collect_documents', 'get_numeric_evidence',
          'generate_answer', '_review_documentary_answer', 'validate_citations', 'ask_rag')
TOKEN_KEYS = ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')


def json_default(value):
    if isinstance(value, set):
        return sorted(value)
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, 'item'):
        return value.item()
    raise TypeError(f'Tipo no serializable: {type(value).__name__}')


def measure(client, case):
    """Observa las funciones originales y el SDK, sin sustituir sus resultados."""
    trace = dict(case, stages=[], api_calls=[], classification='pendiente_revision_manual')
    active = []
    start = time.monotonic()
    with ExitStack() as stack:
        provider = rag.get_claude_client()
        create = provider.messages.create

        def sdk_create(*args, **kwargs):
            call = dict(stage=active[-1] if active else None, model=kwargs.get('model'))
            trace['api_calls'].append(call)
            tick = time.monotonic()
            try:
                response = create(*args, **kwargs)
                call['usage'] = {key: getattr(response.usage, key, 0) or 0 for key in TOKEN_KEYS}
                call['stop_reason'] = response.stop_reason
                call['response'] = '\n'.join(b.text for b in response.content if b.type == 'text')
                return response
            except Exception as error:
                call.update(error_type=type(error).__name__, http_status=getattr(error, 'status_code', None))
                raise
            finally:
                call['seconds'] = round(time.monotonic() - tick, 3)

        stack.enter_context(patch.object(provider.messages, 'create', sdk_create))

        def observe(name):
            original = getattr(rag, name)

            def invoke(*args, **kwargs):
                event = dict(stage=name)
                trace['stages'].append(event)
                active.append(name)
                if args and name != 'validate_citations':
                    event['question'] = args[0]
                if name in ('generate_answer', '_review_documentary_answer'):
                    event['context'] = copy.deepcopy(args[-1])
                if name == '_review_documentary_answer':
                    event['draft'] = args[1]
                try:
                    result = original(*args, **kwargs)
                    event['result'] = copy.deepcopy(result)
                    return result
                except Exception as error:
                    event['error_type'] = type(error).__name__
                    raise
                finally:
                    active.pop()

            return invoke

        for name in STAGES:
            stack.enter_context(patch.object(rag, name, observe(name)))
        response = client.post('/api/question', json={'question': case['question']})
        trace.update(http_status=response.status_code, result=response.get_json())
    trace['seconds'] = round(time.monotonic() - start, 3)
    trace['tokens'] = {key: sum(c.get('usage', {}).get(key, 0) for c in trace['api_calls']) for key in TOKEN_KEYS}
    result = trace['result'] or {}
    trace['outcome'] = ('error_tecnico' if trace['http_status'] != 200 else
                        'rechazo' if result.get('text') == rag.REFUSAL else
                        'respuesta_emitida' if result.get('text') and result.get('passages') else
                        'respuesta_invalida')
    return trace


def write_report(folder, rows, info):
    counts = {name: sum(r['outcome'] == name for r in rows)
              for name in ('respuesta_emitida', 'rechazo', 'error_tecnico', 'respuesta_invalida')}
    summary = dict(info, completed=len(rows), outcomes=counts,
                   api_calls=sum(len(r['api_calls']) for r in rows),
                   tokens={key: sum(r['tokens'][key] for r in rows) for key in TOKEN_KEYS},
                   quality='Pendiente de revisión humana de afirmaciones y cobertura')
    (folder / 'resumen.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Piloto de calidad de respuestas', '', f"Colección: `{info['collection']}`.", '',
             'Las respuestas emitidas no equivalen a respuestas correctas. El control negativo se cuenta entre los rechazos.',
             'La clasificación de fidelidad y cobertura queda pendiente de revisión de los pasajes.', '',
             'Los tokens reflejan respuestas recibidas del SDK. No permiten medir solicitudes fallidas ni reintentos internos del proveedor.', '',
             '| Caso | HTTP | Resultado técnico | Llamadas SDK |', '|---|---:|---|---:|']
    lines += [f"| {r['id']} | {r['http_status']} | {r['outcome']} | {len(r['api_calls'])} |" for r in rows]
    for row in rows:
        lines += ['', f"## {row['id']}", '', row['question'], '', row['result'].get('text', '(Sin respuesta)') if row['result'] else '(Sin respuesta)',
                  '', 'Revisión pendiente: ' + row['review'], '', 'Fuentes publicadas:']
        for passage in (row['result'] or {}).get('passages', []):
            lines += ['', f"- {passage['id']}: " + json.dumps(passage['sources'], ensure_ascii=False)]
        lines += ['', 'La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.']
    (folder / 'informe.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', default='historia_04')
    parser.add_argument('--ejecutar', action='store_true', help='Realiza llamadas reales de pago a Anthropic.')
    parser.add_argument('--ids', nargs='+', choices=[case['id'] for case in CASES])
    args = parser.parse_args()
    cases = [case for case in CASES if args.ids is None or case['id'] in args.ids]
    for case in cases:
        print(case['id'], '·', case['question'], flush=True)
    if not args.ejecutar:
        print('Solo planificación. Añade --ejecutar para usar Flask y Claude con coste de API.')
        return
    print('Cargando la colección y los modelos locales…', flush=True)
    select_build(args.build)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    folder = rag.ROOT / 'data/evaluation/calidad_catalogo' / args.build / stamp
    folder.mkdir(parents=True, exist_ok=False)
    info = dict(collection=rag.COLLECTION_NAME, build=args.build, claude_model=rag.CLAUDE_MODEL,
                created_utc=stamp, planned_ids=[c['id'] for c in cases],
                code_sha256={name: hashlib.sha256((rag.ROOT / name).read_bytes()).hexdigest()
                             for name in ('src/rag_documental.py', 'src/hybrid.py', 'src/api/backend.py',
                                          'src/api/main.py', 'src/evaluation/calidad_catalogo.py')})
    print('Resultados:', folder, flush=True)
    rows = []
    with (folder / 'trazas.jsonl').open('x', encoding='utf-8') as stream, app.test_client() as client:
        for case in cases:
            print('Evaluando', case['id'], '…', flush=True)
            row = measure(client, case)
            stream.write(json.dumps(row, ensure_ascii=False, default=json_default) + '\n')
            stream.flush()
            rows.append(row)
            summary = write_report(folder, rows, info)
            print(case['id'], '· HTTP', row['http_status'], '·', row['outcome'],
                  '· llamadas SDK', len(row['api_calls']), '· segundos', row['seconds'], flush=True)
            if row['outcome'] in ('error_tecnico', 'respuesta_invalida'):
                print('Se detiene el piloto para revisar el fallo antes de consumir más API.', flush=True)
                break
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(folder / 'informe.md')


if __name__ == '__main__':
    main()
