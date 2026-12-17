
from pathlib import Path
import math
import re
import unicodedata

import duckdb


# ==================================================
# 1. CONFIGURACION
# ==================================================

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

REFUSAL = "No dispongo de evidencia suficiente para responder"


# ==================================================
# 2. CATALOGOS CONTROLADOS
# ==================================================

COUNTRIES_ES = {
    "espana": "Spain",
    "francia": "France",
    "alemania": "Germany",
    "italia": "Italy",
    "portugal": "Portugal",
    "reino unido": "United Kingdom",
    "estados unidos": "United States",
    "japon": "Japan",
    "china": "China",
    "india": "India",
    "mexico": "Mexico",
    "brasil": "Brazil",
    "argentina": "Argentina",
    "canada": "Canada",
    "australia": "Australia",
    "rusia": "Russian Federation",
    "suiza": "Switzerland",
    "paises bajos": "Netherlands",
    "belgica": "Belgium",
    "grecia": "Greece",
    "irlanda": "Ireland",
    "chile": "Chile",
    "colombia": "Colombia",
    "peru": "Peru",
    "polonia": "Poland",
}

# Nombres exactos encontrados en nuestras tablas.
INDICATORS = {
    "gdp": "Gross Domestic Product (GDP)",
    "gdp_pc": "Gross Domestic Product (GDP) per capita",
    "households": (
        "Household consumption expenditure "
        "(including Non-profit institutions "
        "serving households)"
    ),
    "final_consumption": "Final consumption expenditure",
    "government": (
        "General government final consumption expenditure"
    ),
    "investment": "Gross capital formation",
    "fixed_investment": (
        "Gross fixed capital formation "
        "(including Acquisitions less disposals of valuables)"
    ),
    "exports": "Exports of goods and services",
    "imports": "Imports of goods and services",
}

# Cada configuracion identifica una serie concreta.
# Evita mezclar monedas y años base.
SERIES = {
    "constant": {
        "table": "un_national_accounts",
        "file": "Download-GDPconstant-USD-all.xlsx",
        "unit": "constant 2020 USD",
    },
    "current": {
        "table": "un_other_national_accounts",
        "file": "Download-GDPcurrent-USD-all.xlsx",
        "unit": "current USD",
    },
    "growth": {
        "table": "un_other_national_accounts",
        "file": "Download-GDPgrowth-USD-all.xlsx",
        "unit": "annual percent change",
    },
    "gdp_pc_current": {
        "table": "un_other_national_accounts",
        "file": "Download-GDPPC-USD-all.xlsx",
        "unit": "current USD per person",
    },
    "gdp_pc_constant": {
        "table": "un_other_national_accounts",
        "file": "Download-GDPPCconstant-USD-all.xlsx",
        "unit": "constant 2020 USD per person",
    },
    "gdp_pc_growth": {
        "table": "un_other_national_accounts",
        "file": "Download-GDPPCgrowth-USD-all.xlsx",
        "unit": "annual percent change",
    },
}


# ==================================================
# 3. FUNCIONES AUXILIARES
# ==================================================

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


def format_number(value, decimals=2):
    return (
        f"{value:,.{decimals}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def wants_un_accounts(question):
    text = normalize(question)

    return any(
        contains(text, term)
        for term in [
            "onu",
            "naciones unidas",
            "united nations"
        ]
    )


# ==================================================
# 4. IDENTIFICAR PAISES
# ==================================================

def detect_countries(question, available):
    from src.economics.consultas_economicas import conectar, cargar_catalogo, detectar_paises
    text = normalize(question)
    found = set()

    with conectar() as con:
        paises, _ = cargar_catalogo(con)
    codes = set(detectar_paises(question, paises))
    found.update(name for code, name in paises if code in codes and name in available)

    for country in available:
        if contains(text, normalize(country)):
            found.add(country)

    for spanish, english in COUNTRIES_ES.items():
        if contains(text, spanish) and english in available:
            found.add(english)

    return sorted(found)


# ==================================================
# 5. IDENTIFICAR INDICADOR Y SERIE
# ==================================================

def detect_indicator(question):
    text = normalize(question)

    if any(term in text for term in [
        "pib per capita",
        "pib por habitante",
        "pib por persona",
        "gdp per capita",
    ]):
        return "gdp_pc"

    if any(term in text for term in [
        "consumo de los hogares",
        "consumo de hogares",
        "consumo de las familias",
    ]):
        return "households"

    if any(term in text for term in [
        "consumo del gobierno",
        "consumo publico",
        "consumo de las administraciones",
    ]):
        return "government"

    if "consumo final" in text:
        return "final_consumption"

    if any(term in text for term in [
        "formacion bruta de capital fijo",
        "inversion fija",
    ]):
        return "fixed_investment"

    if any(term in text for term in [
        "formacion bruta de capital",
        "inversion total",
    ]):
        return "investment"

    if "exportaciones" in text:
        return "exports"

    if "importaciones" in text:
        return "imports"

    if any(term in text for term in [
        "pib",
        "gdp",
        "producto interior bruto",
    ]):
        return "gdp"

    return None


def detect_series(question, indicator_key):
    text = normalize(question)

    growth = any(term in text for term in [
        "tasa de crecimiento",
        "crecimiento anual",
        "variacion anual",
        "tasa de variacion",
    ])

    if not growth and any(term in text for term in [
        "crecimiento del pib",
        "cuanto crecio el pib",
        "cuanto cayo el pib",
    ]):
        growth = True

    constant = any(term in text for term in [
        "pib real",
        "precios constantes",
        "dolares constantes",
        "pib constante",
        "consumo real",
        "inversion real",
        "en terminos reales",
    ])

    current = any(term in text for term in [
        "precios corrientes",
        "dolares corrientes",
        "pib nominal",
        "consumo nominal",
    ])

    # No elegir una serie cuando el usuario pide
    # simultaneamente dos bases incompatibles.
    if constant and current:
        return None

    if indicator_key == "gdp_pc":
        if growth:
            return "gdp_pc_growth"
        return "gdp_pc_constant" if constant else "gdp_pc_current"

    if growth:
        return "growth"

    return "constant" if constant else "current"


# ==================================================
# 6. IDENTIFICAR AÑOS
# ==================================================

def detect_years(question):
    text = normalize(question)

    years = list(dict.fromkeys(
        int(y)
        for y in re.findall(
            r"\b(?:19|20)\d{2}\b",
            text
        )
    ))

    if not years or len(years) > 2:
        return []

    if len(years) == 1:
        match = re.search(
            r"(\d+)\s+anos?\s+(?:atras|antes)",
            text
        )

        if match:
            years.append(
                years[0] - int(match.group(1))
            )

    if len(years) == 2 and any(
        term in text for term in [
            "entre ",
            "desde ",
            "evolucion",
            "serie historica",
        ]
    ):
        start, end = sorted(years)

        if end - start > 50:
            return []

        years = list(range(start, end + 1))

    years = sorted(set(years))

    if not all(1900 <= y <= 2100 for y in years):
        return []

    return years


# ==================================================
# 7. CONSULTA SQL
# ==================================================

def query_un_accounts(question):
    if not wants_un_accounts(question):
        return None

    text = normalize(question)

    # Dejar las preguntas explicativas para
    # el RAG documental.
    if any(term in text for term in [
        "por que",
        "causas",
        "explica",
        "factores",
        "consecuencias",
    ]):
        return None

    indicator_key = detect_indicator(question)
    years = detect_years(question)

    if indicator_key is None or not years:
        return REFUSAL

    series_key = detect_series(
        question, indicator_key
    )

    if series_key is None:
        return REFUSAL

    config = SERIES[series_key]

    # El PIB per capita no esta en la tabla
    # general de PIB constante/corriente.
    if indicator_key == "gdp_pc":
        if series_key not in [
            "gdp_pc_current",
            "gdp_pc_constant",
            "gdp_pc_growth",
        ]:
            return REFUSAL

    elif series_key.startswith("gdp_pc"):
        return REFUSAL

    # Solo los nombres de tablas predefinidos
    # llegan a la instruccion SQL.
    table = config["table"]

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        available = {
            row[0]
            for row in con.execute(
                f"SELECT DISTINCT country FROM {table}"
            ).fetchall()
            if row[0]
        }

        countries = detect_countries(
            question, available
        )

        if not countries or len(countries) > 5:
            return REFUSAL

        # Parametros SQL: paises, indicador,
        # archivo concreto, unidad y años.
        rows = con.execute(
            f"""
            SELECT
                country,
                indicator,
                year,
                value,
                unit,
                base_year,
                source,
                dataset,
                original_file
            FROM {table}
            WHERE country = ANY(?)
              AND indicator = ?
              AND original_file = ?
              AND unit = ?
              AND year = ANY(?)
              AND value IS NOT NULL
            ORDER BY country, year
            """,
            [
                countries,
                INDICATORS[indicator_key],
                config["file"],
                config["unit"],
                years,
            ]
        ).fetchall()

    # ==================================================
    # 8. VALIDAR RESULTADOS
    # ==================================================

    records = {}

    for row in rows:
        (
            country, indicator, year, value,
            unit, base_year, source, dataset,
            original_file
        ) = row

        key = (country, year)

        if key in records:
            return REFUSAL

        if value is None or not math.isfinite(value):
            return REFUSAL

        # Verificar nuevamente procedencia y unidad.
        if (
            unit != config["unit"]
            or original_file != config["file"]
        ):
            return REFUSAL

        if series_key in ("constant", "gdp_pc_constant"):
            if base_year != 2020:
                return REFUSAL

        records[key] = {
            "value": value,
            "indicator": indicator,
            "unit": unit,
            "source": source,
            "dataset": dataset,
            "file": original_file,
            "base_year": base_year,
        }

    # Exigir todas las combinaciones solicitadas.
    if any(
        (country, year) not in records
        for country in countries
        for year in years
    ):
        return REFUSAL

    # ==================================================
    # 9. PREPARAR RESPUESTA
    # ==================================================

    first = records[(countries[0], years[0])]

    lines = [
        f"Indicador ONU: {first['indicator']}",
        f"Unidad: {first['unit']}",
        "",
    ]

    for country in countries:
        lines.append(country)

        for year in years:
            value = records[(country, year)]["value"]

            lines.append(
                f"  {year}: {format_number(value)} "
                f"{config['unit']}"
            )

        if len(years) == 2:
            initial = records[
                (country, years[0])
            ]["value"]

            final = records[
                (country, years[1])
            ]["value"]

            difference = final - initial

            if series_key in ("growth", "gdp_pc_growth"):
                lines.append(
                    "  Diferencia: "
                    f"{format_number(difference)} "
                    "puntos porcentuales"
                )
            else:
                lines.append(
                    "  Diferencia absoluta: "
                    f"{format_number(difference)} "
                    f"{config['unit']}"
                )

                if initial != 0:
                    pct = (
                        difference / abs(initial)
                    ) * 100

                    lines.append(
                        "  Variacion porcentual: "
                        f"{pct:+.2f}%"
                    )

        lines.append("")

    if len(countries) == 2 and len(years) == 1:
        year = years[0]
        a, b = countries

        va = records[(a, year)]["value"]
        vb = records[(b, year)]["value"]

        if va != vb:
            higher = a if va > vb else b
            lines.append(
                f"Valor mayor en {year}: {higher}"
            )
            lines.append(
                "Diferencia entre paises: "
                f"{format_number(abs(va - vb))} "
                f"{config['unit']}"
            )

        lines.append("")

    lines.extend([
        "Fuente: United Nations",
        f"Dataset: {first['dataset']}",
        f"Archivo original: {first['file']}",
        f"Unidad original: {first['unit']}",
    ])

    if series_key in ("constant", "gdp_pc_constant"):
        lines.append(
            "Precios constantes, año base 2020."
        )

    elif series_key in ("current", "gdp_pc_current"):
        lines.append(
            "Dolares corrientes: comparacion nominal."
        )

    elif series_key in ("growth", "gdp_pc_growth"):
        lines.append(
            "Tasa de variacion anual expresada en porcentaje."
        )

    return "\n".join(lines)


# ==================================================
# 10. INTERFAZ PARA EL RAG
# ==================================================

def responder_un_accounts(question):
    return query_un_accounts(question)


# ==================================================
# 11. PRUEBAS
# ==================================================

if __name__ == "__main__":

    tests = [
        "Dame el PIB real de España en 2020 según Naciones Unidas",
        "Dame el PIB nominal de España en 2020 según la ONU",
        "¿Cuál fue el crecimiento anual del PIB de España en 2020 según la ONU?",
        "Dame el PIB per cápita de España en 2020 según Naciones Unidas",
        "¿Cómo evolucionó el consumo de hogares de Francia entre 2010 y 2020 según la ONU, en dólares constantes?",
    ]

    for question in tests:
        print("\n" + "=" * 70)
        print("PREGUNTA:", question)
        print("RESPUESTA:")
        print(responder_un_accounts(question))
