
from pathlib import Path
import math
import re
import unicodedata

import duckdb


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "databases" / "relational" / "economic_history.duckdb"

REFUSAL = "No dispongo de evidencia suficiente para responder"

# Primera lista de nombres en espanol.
# Se puede ampliar utilizando nuestro catalogo de paises.
COUNTRIES = {
    "espana": "ESP",
    "francia": "FRA",
    "alemania": "DEU",
    "italia": "ITA",
    "portugal": "PRT",
    "reino unido": "GBR",
    "estados unidos": "USA",
    "japon": "JPN",
    "china": "CHN",
    "india": "IND",
    "mexico": "MEX",
    "brasil": "BRA",
    "argentina": "ARG",
    "canada": "CAN",
    "australia": "AUS",
    "rusia": "RUS",
    "corea del sur": "KOR",
    "chile": "CHL",
    "colombia": "COL",
    "peru": "PER",
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        char for char in text
        if not unicodedata.combining(char)
    )


def contains(text, phrase):
    return re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        text
    ) is not None


def get_country(question):
    from src.economics.consultas_economicas import conectar, cargar_catalogo, detectar_paises
    with conectar() as con:
        paises, _ = cargar_catalogo(con)
    matches = set(detectar_paises(question, paises))

    # Esta primera version exige un pais no ambiguo.
    if len(matches) != 1:
        return None

    return next(iter(matches))


def get_years(question):
    text = normalize(question)

    years = list(dict.fromkeys(
        int(y)
        for y in re.findall(r"\b(?:19|20)\d{2}\b", text)
    ))

    if not years or len(years) > 2:
        return []

    if len(years) == 1:
        match = re.search(
            r"(\d+)\s+anos?\s+(?:atras|antes)",
            text
        )
        if match:
            years.append(years[0] - int(match.group(1)))

    if len(years) == 2 and any(
        term in text for term in [
            "entre ", "desde ", "evolucion", "serie historica"
        ]
    ):
        start, end = sorted(years)

        if end - start > 50:
            return []

        years = list(range(start, end + 1))

    return sorted(set(years))


def format_number(value, decimals=2):
    return (
        f"{value:,.{decimals}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def query_maddison(country, years):
    """
    PIB per capita historico.
    Unidad: dolares internacionales de 2011, PPA.
    """
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        rows = con.execute(
            """
            SELECT country, year, gdp_per_capita,
                   gdp_per_capita_unit, dataset_version
            FROM maddison_countries
            WHERE country_code = ?
              AND year = ANY(?)
            ORDER BY year
            """,
            [country, years]
        ).fetchall()

    valid = {
        year: (name, value, unit, version)
        for name, year, value, unit, version in rows
        if value is not None and math.isfinite(value)
    }

    if any(year not in valid for year in years):
        return REFUSAL

    lines = ["PIB per capita historico - Maddison Project", ""]

    for year in years:
        name, value, unit, version = valid[year]
        lines.append(
            f"{name}, {year}: {format_number(value)}"
        )

    lines.extend([
        "",
        f"Unidad: {valid[years[0]][2]}",
        "Fuente: Maddison Project Database",
        f"Version: {valid[years[0]][3]}",
        "No son dolares corrientes ni PIB total."
    ])

    if len(years) == 2:
        initial = valid[years[0]][1]
        final = valid[years[1]][1]

        if initial != 0:
            pct = (final - initial) / abs(initial) * 100
            lines.append(
                f"Variacion entre ambos anos: {pct:+.2f}%"
            )

    return "\n".join(lines)


def query_un_population(country, years):
    """
    Poblacion a 1 de julio.
    TPopulation1July esta expresada en miles.
    """
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        rows = con.execute(
            """
            SELECT Location, year,
                   TRY_CAST(TPopulation1July AS DOUBLE),
                   data_status, Variant
            FROM un_population
            WHERE ISO3_code = ?
              AND year = ANY(?)
              AND Variant = 'Medium'
            ORDER BY year
            """,
            [country, years]
        ).fetchall()

    valid = {
        year: (name, value, status, variant)
        for name, year, value, status, variant in rows
        if value is not None and math.isfinite(value)
    }

    if any(year not in valid for year in years):
        return REFUSAL

    lines = [
        "Poblacion a 1 de julio - Naciones Unidas",
        ""
    ]

    for year in years:
        name, value, status, variant = valid[year]

        # Dato original en miles de habitantes.
        population = value * 1000

        lines.append(
            f"{name}, {year}: "
            f"{format_number(population, 0)} habitantes "
            f"({status})"
        )

    lines.extend([
        "",
        "Fuente: United Nations",
        "Dataset: World Population Prospects 2024",
        "Variante: Medium",
        "Indicador: TPopulation1July",
        "Unidad original: miles de personas",
        "Valores convertidos a personas multiplicando por 1.000.",
        "Los valores etiquetados como projection son proyecciones."
    ])

    if len(years) == 2:
        first = valid[years[0]][1]
        last = valid[years[1]][1]

        if first != 0:
            pct = (last - first) / abs(first) * 100
            lines.append(
                f"Variacion de poblacion: {pct:+.2f}%"
            )

    return "\n".join(lines)


def responder_fuentes(pregunta):
    """
    None: pregunta no reconocida por este modulo.
    REFUSAL: consulta reconocida, pero sin datos suficientes.
    Texto: evidencia numerica obtenida desde DuckDB.
    """
    text = normalize(pregunta)
    years = get_years(pregunta)

    is_gdp_pc = any(
        term in text for term in [
            "pib per capita", "pib por habitante",
            "pib por persona", "gdp per capita",
            "producto interior bruto per capita"
        ]
    )

    is_population = any(
        term in text for term in [
            "poblacion", "habitantes", "population"
        ]
    ) and not is_gdp_pc

    if not is_gdp_pc and not is_population:
        return None

    # Las preguntas causales siguen siendo documentales.
    if any(term in text for term in [
        "por que", "causas", "explica",
        "factores", "consecuencias"
    ]):
        return None

    # Maddison si se pide expresamente o si el ano
    # es anterior a la cobertura de World Bank.
    use_maddison = is_gdp_pc and (
        "maddison" in text
        or (years and min(years) < 1960)
    )

    # Poblacion de la ONU: se usa esta fuente para
    # poblacion total y se indica estimacion/proyeccion.
    use_un = is_population

    if not use_maddison and not use_un:
        return None

    country = get_country(pregunta)

    if not country or not years:
        return REFUSAL

    # Limites documentados del proyecto.
    if min(years) < 1900 or max(years) > 2100:
        return REFUSAL

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    if use_maddison:
        return query_maddison(country, years)

    return query_un_population(country, years)


if __name__ == "__main__":
    tests = [
        "Dame el PIB per capita de España en 1900",
        "Compara el PIB per capita de España en 1900 y 1950 segun Maddison",
        "Dame la poblacion de Japon en 1960",
        "Cual es la poblacion prevista de España en 2030",
    ]

    for question in tests:
        print("\n" + "=" * 65)
        print("PREGUNTA:", question)
        print("RESPUESTA:")
        print(responder_fuentes(question))
