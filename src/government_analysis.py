"""Cruce descriptivo de años completos de gobierno y variación real del PIB."""
import calendar
from collections import defaultdict
import math
import re
from statistics import mean

import duckdb

if __package__:
    from . import consultas_economicas as wb
else:
    import consultas_economicas as wb


CPDS = wb.DB_PATH.parent / "government_periods_staging.duckdb"
GROWTH = "NY.GDP.MKTP.KD.ZG"
# Alias de partidos por país. La sigla tiene que constar en la ficha CPDS.
PARTIES = {
    "ESP": {"socialistas?": "PSOE", "populares": "PP", "partido popular": "PP"},
}


def full_years(rows, party):
    """Excluir años incompletos y cambios de partido, sumar renovaciones."""
    days = defaultdict(int)
    labels = defaultdict(set)
    excluded = set()
    for year, government, duration, status in rows:
        if status != "complete" or duration is None or duration < 0:
            excluded.add(year)
        elif duration:
            days[year] += duration
            labels[year].add(government or "")
    return {y: sorted(labels[y]) for y in sorted(days)
            if y not in excluded and days[y] == 365 + calendar.isleap(y)
            and all(f"({party})" in name for name in labels[y])}


def government_growth(question):
    q = wb.normalizar(question)
    if not (re.search(r"\bgobiernos?\b", q) and re.search(r"\b(pib|gdp)\b", q)):
        return None
    if not re.search(r"\b(?:crec\w*|decrec\w*|subi\w*|baj\w*|cay\w*|caida|aument\w*|"
                     r"reduj\w*|disminu\w*|evolu\w*|vari\w*|contraj\w*)\b", q):
        return None
    if (not CPDS.is_file() or re.search(
            r"\d|nominal|corriente|per capita|por habitante|ppa|inflacion|deuda|"
            r"desempleo|fmi|onu|previs|futur|dolares|euros|presiden|durante la|"
            r"anterior|ultimo|actual|pandemia|crisis|compar|solo con", q)):
        return None
    with wb.conectar() as con:
        countries, _ = wb.cargar_catalogo(con)
        codes = wb.detectar_paises(q, countries)
        if len(codes) != 1:
            return None
        code = codes[0]
        country = dict(countries)[code]
        with duckdb.connect(str(CPDS), read_only=True) as cabinets:
            rows = cabinets.execute("""
                SELECT year, government, days_in_year, row_status FROM government_years
                WHERE country = ? ORDER BY year, source_row
            """, [country]).fetchall()
        parties = {party for pattern, party in PARTIES.get(code, {}).items()
                   if re.search(r"\b(?:" + pattern + r")\b", q)}
        for _, name, _, _ in rows:
            for label in re.findall(r"\(([A-Z]{2,10})\)", name or ""):
                if wb.contiene(q, label.lower()):
                    parties.add(label)
        if len(parties) != 1:
            return None
        party = parties.pop()
        years = full_years(rows, party)
        if not years:
            return None
        data = wb.consultar_serie(con, codes, {"code": GROWTH}, list(years))
    rates = {row[4]: row[5] for row in data if row[6] == "annual %" and math.isfinite(row[5])}
    if len(rates) != len(data) or rates.keys() != years.keys():
        return None
    rising = sum(x > 0 for x in rates.values())
    falling = [str(y) for y, x in rates.items() if x < 0]
    flat = len(rates) - rising - len(falling)
    period = f"{min(years)}–{max(years)}"
    average = wb.formatear_numero(mean(rates.values()))
    counts = f"{rising} años de crecimiento y {len(falling)} de caída"
    if flat:
        counts += f", con {flat} sin variación"
    values = "\n".join(f"{y} | {wb.formatear_numero(x)} %" for y, x in rates.items())
    terms = "\n".join(f"{y} | {', '.join(names)}" for y, names in years.items())
    sources = [
        {"metadata": {"document_type": "duckdb", "source": "World Bank",
                      "document": f"PIB real · variación anual ({code})",
                      "url": f"https://data.worldbank.org/indicator/{GROWTH}?locations={code}"},
         "text": f"{country} · {GROWTH} · {len(years)} años seleccionados según F2\n"
                 f"Media aritmética de las tasas anuales de {period}: {average} %\n"
                 f"{counts}\nAño | Variación anual\n{values}"},
        {"metadata": {"document_type": "duckdb", "source": "CPDS",
                      "document": "Government Composition 1960–2024", "url": "https://cpds-data.org/data/"},
         "text": f"{country} · {party} · años naturales completos hasta {max(row[0] for row in rows)}\n{terms}"},
    ]
    dates = " y ".join(filter(None, [", ".join(falling[:-1]), *falling[-1:]]))
    declines = f" El PIB cayó en {dates}." if dates else ""
    display = "España" if code == "ESP" else country
    answer = (
        f"En {display}, el PIB real registró {counts} en los {len(years)} años naturales "
        f"completos con gobiernos del {party} durante el periodo {period} [F1] [F2]."
        f"{declines} La media de las tasas anuales fue del **{average} %** [F1] [F2].\n\n"
        "Se excluyen los años de cambio de partido. Estas cifras describen lo que ocurrió "
        "durante esos gobiernos y por sí solas no permiten atribuirles las subidas o caídas."
    )
    return answer, sources
