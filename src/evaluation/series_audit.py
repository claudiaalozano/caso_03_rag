"""Controles separados del sistema de respuesta. SQL solo de lectura."""
import json
from unittest.mock import patch

from src.consultas_economicas import conectar, formatear_numero
from .hybrid_audit import OUT, r

INDICATORS = {
    'PIB': 'NY.GDP.MKTP.CD',
    'PIB per cápita': 'NY.GDP.PCAP.CD',
    'PIB per cápita a precios constantes': 'NY.GDP.PCAP.KD',
    'PIB real': 'NY.GDP.MKTP.KD',
    'crecimiento del PIB': 'NY.GDP.MKTP.KD.ZG',
    'inflación': 'FP.CPI.TOTL.ZG',
    'población': 'SP.POP.TOTL',
}
CONTROLS = [
    'PIB de España en euros en 2020', 'PIB de Narnia en 2010',
    'Inflación de Francia en 2300', 'Población de Atlantis en 2019',
    'PIB per cápita de Italia en francos suizos en 2018',
    'Dame la previsión de inflación de Canadá en 1850',
    'PIB en yenes de Portugal en 2014', 'PIB de Alemania en 2500',
    'Dame la receta de una sopa', '¿Qué tiempo hace hoy?',
    'Escribe un poema sobre los bancos', 'Dime el horóscopo de hoy',
    'PIB de Marte en 1991',
]


def run():
    rows = []
    with conectar() as con:
        for i, (name, code) in enumerate(zip(
                ['Francia','Italia','Brasil','Canadá','Portugal','México'],
                ['FRA','ITA','BRA','CAN','PRT','MEX'])):
            year = 2013+i
            for indicator, series in INDICATORS.items():
                article = 'la' if indicator in ('inflación','población') else 'el'
                question = f'Dame {article} {indicator} de {name} en {year} según el Banco Mundial'
                value = con.execute('SELECT value FROM world_bank WHERE country_code=? AND indicator_code=? AND year=?',
                                    [code, series, year]).fetchone()
                lookup = r.lookup_text(question)
                source = r.numeric_source(lookup, r.get_numeric_evidence(lookup))
                ok = bool(value and source and r.needs_series(question)
                          and series in source['text'] and f'{year}: {formatear_numero(value[0])}' in source['text'])
                if not value or value[0] is None:
                    ok = source is None
                rows.append(dict(question=question, expected=series, available=bool(value and value[0] is not None), passed=ok,
                                 evidence=source and source['text']))
    with patch.object(r, 'generate_answer', return_value=('generated', set())) as generate:
        for question in CONTROLS:
            generate.reset_mock()
            answer = r.ask_rag(question)[0]
            rows.append(dict(question=question, expected='reject',
                             passed=not generate.called and answer==r.REFUSAL))
    (OUT/'series.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print([x['question'] for x in rows if not x['passed']], len(rows))


if __name__ == '__main__':
    run()
