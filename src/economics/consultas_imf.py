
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
# 2. FUNCIONES AUXILIARES
# ==================================================

def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    )


def contains(text, phrase):
    return re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        text
    ) is not None


def format_number(value, decimals=3):
    return (
        f"{value:,.{decimals}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


# ==================================================
# 3. PAISES
# ==================================================

COUNTRIES_ES = {
    "espana": "Spain",
    "francia": "France",
    "alemania": "Germany",
    "italia": "Italy",
    "portugal": "Portugal",
    "reino unido": "United Kingdom",
    "estados unidos": "United States",
    "eeuu": "United States",
    "japon": "Japan",
    "china": "China",
    "india": "India",
    "mexico": "Mexico",
    "brasil": "Brazil",
    "argentina": "Argentina",
    "canada": "Canada",
    "australia": "Australia",
    "rusia": "Russia",
    "corea del sur": "Korea",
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


# ==================================================
# 4. INDICADORES DEL FMI
# ==================================================

INDICATORS = {
    "gdp_nominal": {
        "code": "NGDPD",
        "unit": "miles de millones de USD",
        "rate": False
    },
    "gdp_growth": {
        "code": "NGDP_RPCH",
        "unit": "% anual",
        "rate": True
    },
    "inflation": {
        "code": "PCPIPCH",
        "unit": "% anual",
        "rate": True
    },
    "unemployment": {
        "code": "LUR",
        "unit": "% de la fuerza laboral",
        "rate": True
    },
    "gdp_per_capita": {
        "code": "NGDPDPC",
        "unit": "USD por persona",
        "rate": False
    },
    "public_debt": {
        "code": "GGXWDG_NGDP",
        "unit": "% del PIB",
        "rate": True
    }
}


# ==================================================
# 5. DETECTAR SI CORRESPONDE CONSULTAR EL FMI
# ==================================================

def wants_imf(question):
    text = normalize(question)

    # Referencia explicita al FMI.
    explicit_imf = any(
        contains(text, term)
        for term in [
            "fmi",
            "imf",
            "fondo monetario internacional"
        ]
    )

    if explicit_imf:
        return True

    # Preguntas sobre previsiones macroeconomicas.
    forecast_terms = [
        "prevision",
        "previsiones",
        "previsto",
        "prevista",
        "preve",
        "proyeccion",
        "proyecciones",
        "proyectado",
        "proyectada",
        "pronostico",
        "pronosticos"
    ]

    return any(
        contains(text, term)
        for term in forecast_terms
    )


# ==================================================
# 6. DETECTAR PAISES
# ==================================================

def detect_countries(question, available):
    from src.economics.consultas_economicas import conectar, cargar_catalogo, detectar_paises
    text = normalize(question)
    matches = set()

    with conectar() as con:
        paises, _ = cargar_catalogo(con)
    codes = set(detectar_paises(question, paises))
    matches.update(name for code, name in paises if code in codes and name in available)

    # Buscar nombres que figuran en DuckDB.
    for name in available:
        if contains(text, normalize(name)):
            matches.add(name)

    # Traducir nombres de paises en espanol.
    for spanish, english in COUNTRIES_ES.items():
        if (
            contains(text, spanish)
            and english in available
        ):
            matches.add(english)

    return sorted(matches)


# ==================================================
# 7. DETECTAR INDICADOR
# ==================================================

def detect_indicator(question):
    text = normalize(question)

    # 1. PIB per capita.
    if any(term in text for term in [
        "pib per capita",
        "pib por habitante",
        "pib por persona",
        "gdp per capita"
    ]):
        return INDICATORS["gdp_per_capita"]

    # 2. Inflacion.
    if any(term in text for term in [
        "inflacion",
        "inflation"
    ]):
        return INDICATORS["inflation"]

    # 3. Desempleo.
    if any(term in text for term in [
        "desempleo",
        "tasa de paro",
        "unemployment"
    ]):
        return INDICATORS["unemployment"]

    # 4. Deuda publica.
    if any(term in text for term in [
        "deuda publica",
        "deuda del gobierno",
        "deuda publica sobre el pib"
    ]):
        return INDICATORS["public_debt"]

    # 5. No confundir crecimiento economico
    # con crecimiento de otros indicadores.
    other_growth = [
        "crecimiento de la poblacion",
        "crecimiento demografico",
        "crecimiento del empleo",
        "crecimiento de las exportaciones",
        "crecimiento de las importaciones",
        "crecimiento de los salarios"
    ]

    if any(term in text for term in other_growth):
        return None

    # 6. Crecimiento del PIB real.
    growth_terms = [
        "crecimiento",
        "crecio el pib",
        "cayo el pib",
        "aumento el pib",
        "disminuyo el pib",
        "tasa de crecimiento",
        "variacion del pib",
        "growth"
    ]

    if any(term in text for term in growth_terms):
        # Ahora reconocemos:
        # "prevision de crecimiento de Espana en 2027"
        # aunque no aparezca expresamente "PIB".
        return INDICATORS["gdp_growth"]

    # 7. PIB nominal en dolares.
    if any(term in text for term in [
        "pib",
        "gdp",
        "producto interior bruto"
    ]):
        # El PIB real en niveles no se debe confundir
        # con el PIB nominal en dolares.
        if any(term in text for term in [
            "pib real",
            "pib constante",
            "pib a precios constantes"
        ]):
            return None

        return INDICATORS["gdp_nominal"]

    return None


# ==================================================
# 8. DETECTAR ANOS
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

    # Ejemplo: 2020 comparado con cinco anos atras.
    if len(years) == 1:
        match = re.search(
            r"(\d+)\s+anos?\s+(?:atras|antes)",
            text
        )

        if match:
            years.append(
                years[0] - int(match.group(1))
            )

    # Series temporales.
    if len(years) == 2 and any(
        term in text for term in [
            "entre ",
            "desde ",
            "evolucion",
            "serie historica"
        ]
    ):
        start, end = sorted(years)

        if end - start > 30:
            return []

        years = list(range(start, end + 1))

    years = sorted(set(years))

    # Limites de nuestra base economica.
    if not all(
        1900 <= year <= 2100
        for year in years
    ):
        return []

    return years


# ==================================================
# 9. CONSULTAR EL FMI EN DUCKDB
# ==================================================

def query_imf(question):

    # Solo intervenir en consultas del FMI
    # o previsiones economicas.
    if not wants_imf(question):
        return None

    text = normalize(question)

    # Las preguntas causales se resolveran
    # mediante recuperacion documental.
    explanatory_terms = [
        "por que",
        "causas",
        "factores",
        "explica",
        "consecuencias"
    ]

    if any(
        contains(text, term)
        for term in explanatory_terms
    ):
        return None

    indicator = detect_indicator(question)
    years = detect_years(question)

    if indicator is None or not years:
        return REFUSAL

    # No presentar proyecciones antiguas como previsiones
    # actuales si la pregunta es ambigua.
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        available = {
            row[0]
            for row in con.execute(
                "SELECT DISTINCT country FROM imf"
            ).fetchall()
            if row[0]
        }

        countries = detect_countries(
            question,
            available
        )

        if not countries or len(countries) > 5:
            return REFUSAL

        # Consulta parametrizada: el usuario
        # no puede introducir SQL arbitrario.
        rows = con.execute(
            """
            SELECT
                country,
                year,
                value,
                indicator,
                indicator_code,
                unit,
                scale,
                currency,
                data_status,
                publication_date,
                dataset
            FROM imf
            WHERE country = ANY(?)
              AND indicator_code = ?
              AND year = ANY(?)
              AND value IS NOT NULL
            ORDER BY country, year
            """,
            [
                countries,
                indicator["code"],
                years
            ]
        ).fetchall()

    # ==============================================
    # 10. VALIDACION DE RESULTADOS
    # ==============================================

    records = {}

    for row in rows:
        (
            country,
            year,
            value,
            name,
            code,
            unit,
            scale,
            currency,
            status,
            publication,
            dataset
        ) = row

        key = (country, year)

        # No seleccionar arbitrariamente
        # entre registros duplicados.
        if key in records:
            return REFUSAL

        if (
            value is None
            or not math.isfinite(value)
        ):
            return REFUSAL

        records[key] = {
            "value": value,
            "name": name,
            "code": code,
            "unit": unit,
            "scale": scale,
            "currency": currency,
            "status": status,
            "publication": publication,
            "dataset": dataset
        }

    # Exigir datos de todos los paises y anos.
    for country in countries:
        for year in years:
            if (country, year) not in records:
                return REFUSAL

    # Comprobar unidades y estados.
    for record in records.values():

        code = indicator["code"]

        if record["code"] != code:
            return REFUSAL

        if record["status"] not in [
            "actual",
            "projection",
            "unknown"
        ]:
            return REFUSAL

        if code == "NGDPD":
            if (
                record["unit"] != "US dollar"
                or record["scale"] != "Billions"
            ):
                return REFUSAL

        elif code == "NGDPDPC":
            if (
                record["unit"] != "US dollar"
                or record["scale"] != "Units"
            ):
                return REFUSAL

        elif code in [
            "NGDP_RPCH",
            "PCPIPCH",
            "GGXWDG_NGDP"
        ]:
            if (
                record["unit"] != "Percent"
                or record["scale"] != "Units"
            ):
                return REFUSAL

        elif code == "LUR":
            if record["scale"] != "Units":
                return REFUSAL

    # Si el usuario pide una prevision, no
    # presentar un dato de estado desconocido
    # como si fuera una proyeccion.
    forecast_requested = any(
        contains(text, term)
        for term in [
            "prevision", "previsiones",
            "previsto", "prevista",
            "preve", "proyeccion",
            "proyecciones", "pronostico"
        ]
    )

    if forecast_requested:
        if any(
            record["status"] != "projection"
            for record in records.values()
        ):
            return REFUSAL

    # ==============================================
    # 11. PREPARAR LA RESPUESTA
    # ==============================================

    first_record = records[
        (countries[0], years[0])
    ]

    lines = [
        f"Indicador FMI: {first_record['name']}",
        f"Codigo: {indicator['code']}",
        f"Unidad mostrada: {indicator['unit']}",
        ""
    ]

    status_names = {
        "actual": "observado",
        "projection": "proyeccion",
        "unknown": "estado no determinado"
    }

    for country in countries:
        lines.append(country)

        for year in years:
            record = records[(country, year)]

            status = status_names[
                record["status"]
            ]

            lines.append(
                f"  {year}: "
                f"{format_number(record['value'])} "
                f"{indicator['unit']} "
                f"({status})"
            )

        # Comparaciones entre dos anos.
        if len(years) == 2:

            first = records[
                (country, years[0])
            ]["value"]

            last = records[
                (country, years[1])
            ]["value"]

            difference = last - first

            if indicator["rate"]:
                lines.append(
                    "  Diferencia: "
                    f"{format_number(difference)} "
                    "puntos porcentuales"
                )
            else:
                lines.append(
                    "  Diferencia absoluta: "
                    f"{format_number(difference)} "
                    f"{indicator['unit']}"
                )

                if first != 0:
                    pct = (
                        difference / abs(first) * 100
                    )
                    lines.append(
                        "  Variacion porcentual: "
                        f"{pct:+.2f}%"
                    )

        lines.append("")

    # ==============================================
    # 12. COMPARAR DOS PAISES
    # ==============================================

    if len(countries) == 2 and len(years) == 1:

        year = years[0]
        a, b = countries

        va = records[(a, year)]["value"]
        vb = records[(b, year)]["value"]

        if va == vb:
            lines.append(
                "Ambos paises tienen el mismo valor."
            )
        else:
            higher = a if va > vb else b

            lines.append(
                f"Valor mayor en {year}: {higher}"
            )

            lines.append(
                "Diferencia absoluta entre paises: "
                f"{format_number(abs(va - vb))} "
                f"{indicator['unit']}"
            )

        lines.append("")

    # ==============================================
    # 13. FUENTE Y METADATOS
    # ==============================================

    lines.extend([
        "Fuente: International Monetary Fund (IMF)",
        f"Dataset: {first_record['dataset']}",
        f"Publicacion: {first_record['publication']}",
        f"Codigo del indicador: {indicator['code']}",
        "",
        "Los valores projection son previsiones, "
        "no datos observados.",
        "Los valores unknown tienen estado "
        "no determinado y no deben presentarse "
        "como observados."
    ])

    return "\n".join(lines)


# ==================================================
# 14. FUNCION PARA NUESTRO RAG
# ==================================================

def responder_imf(question):
    return query_imf(question)


# ==================================================
# 15. PRUEBAS
# ==================================================

if __name__ == "__main__":

    tests = [
        "¿Cual fue el crecimiento del PIB de Espana en 2023 segun el FMI?",
        "¿Cual es la prevision de crecimiento de Espana en 2027?",
        "¿Cual es la prevision de crecimiento de Espana en 2027 segun el FMI?",
        "¿Que inflacion preve el FMI para Espana en 2027?",
        "Compara el desempleo de Espana en 2023 y 2027 segun el FMI",
        "¿Cual es el PIB nominal de Espana en 2027 segun el FMI?"
    ]

    for question in tests:
        print("\n" + "=" * 70)
        print("PREGUNTA:", question)
        print("RESPUESTA:")
        print(responder_imf(question))
