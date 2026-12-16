
from pathlib import Path
import re
import unicodedata

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "databases" / "relational" / "economic_history.duckdb"

REFUSAL = "No dispongo de evidencia suficiente para responder"


# Traducciones de nombres frecuentes.
# El resto se reconoce por su nombre en la base de datos.
PAISES_ES = {
    "espana": "ESP",
    "francia": "FRA",
    "alemania": "DEU",
    "italia": "ITA",
    "portugal": "PRT",
    "reino unido": "GBR",
    "estados unidos": "USA",
    "eeuu": "USA",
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
    "suiza": "CHE",
    "suecia": "SWE",
    "noruega": "NOR",
    "paises bajos": "NLD",
    "belgica": "BEL",
    "grecia": "GRC",
    "irlanda": "IRL",
    "turquia": "TUR",
    "chile": "CHL",
    "colombia": "COL",
    "peru": "PER",
    "polonia": "POL",
}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )


def contiene(texto, termino):
    return re.search(
        r"(?<!\w)" + re.escape(termino) + r"(?!\w)",
        texto
    ) is not None


def conectar():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    return duckdb.connect(str(DB_PATH), read_only=True)


# --------------------------------------------------
# 1. CATALOGO REAL DE LA BASE
# --------------------------------------------------

def cargar_catalogo(con):
    paises = con.execute("""
        SELECT DISTINCT country_code, country
        FROM world_bank
        WHERE country_code IS NOT NULL
          AND country IS NOT NULL
    """).fetchall()

    indicadores = con.execute("""
        SELECT DISTINCT indicator_code, indicator, unit
        FROM world_bank
        WHERE indicator_code IS NOT NULL
    """).fetchall()

    return paises, indicadores


# --------------------------------------------------
# 2. IDENTIFICAR PAISES
# --------------------------------------------------

def detectar_paises(pregunta, paises):
    texto = normalizar(pregunta)

    disponibles = {
        codigo for codigo, nombre in paises
    }

    encontrados = set()

    for nombre, codigo in PAISES_ES.items():
        if codigo in disponibles and contiene(texto, nombre):
            encontrados.add(codigo)

    for codigo, nombre in paises:
        if contiene(texto, normalizar(nombre)):
            encontrados.add(codigo)

    # Admitir codigos ISO de tres letras en mayusculas.
    for codigo, nombre in paises:
        if contiene(pregunta, codigo):
            encontrados.add(codigo)

    return sorted(encontrados)


# --------------------------------------------------
# 3. IDENTIFICAR INDICADOR
# --------------------------------------------------

def detectar_indicador(pregunta, indicadores):
    texto = normalizar(pregunta)

    # Codigos conocidos del Banco Mundial.
    # Siempre verificamos que existan en nuestra tabla.
    if any(x in texto for x in [
        "pib per capita", "pib por habitante",
        "pib por persona", "gdp per capita"
    ]):
        codigo = (
            "NY.GDP.PCAP.KD"
            if "constante" in texto or "real" in texto
            else "NY.GDP.PCAP.CD"
        )

    elif re.search(r"\b(?:(?:crecimiento|variacion)(?: anual)? del|"
                   r"(?:crecio|cayo|aumento|disminuyo) el) pib\b", texto):
        codigo = "NY.GDP.MKTP.KD.ZG"

    elif any(x in texto for x in [
        "pib", "producto interior bruto", "gdp"
    ]):
        codigo = (
            "NY.GDP.MKTP.KD"
            if "constante" in texto or "real" in texto
            else "NY.GDP.MKTP.CD"
        )

    elif "inflacion" in texto:
        codigo = "FP.CPI.TOTL.ZG"

    elif any(x in texto for x in [
        "desempleo", "tasa de paro", "unemployment"
    ]):
        codigo = "SL.UEM.TOTL.ZS"

    elif any(x in texto for x in [
        "poblacion", "population", "habitantes"
    ]):
        codigo = "SP.POP.TOTL"

    else:
        return None

    for code, nombre, unidad in indicadores:
        if code == codigo:
            return {
                "code": code,
                "name": nombre,
                "unit": unidad
            }

    # Si el indicador no existe, no inventamos una serie.
    return None


# --------------------------------------------------
# 4. IDENTIFICAR ANOS
# --------------------------------------------------

def detectar_anos(pregunta):
    texto = normalizar(pregunta)

    anos = [
        int(y) for y in re.findall(
            r"\b(?:19|20)\d{2}\b", texto
        )
    ]

    anos = list(dict.fromkeys(anos))

    if not anos or len(anos) > 2:
        return []

    if len(anos) == 1:
        principal = anos[0]

        match = re.search(
            r"(\d+)\s+anos?\s+(?:atras|antes)",
            texto
        )

        if match:
            anteriores = principal - int(match.group(1))
            anos = [anteriores, principal]

    if len(anos) == 2 and any(
        x in texto for x in [
            "entre ", "desde ", "hasta ",
            "evolucion", "serie historica"
        ]
    ):
        inicio, fin = min(anos), max(anos)

        # No devolver series desmesuradas.
        if fin - inicio > 50:
            return []

        anos = list(range(inicio, fin + 1))

    return sorted(
        y for y in anos
        if 1900 <= y <= 2099
    )


# --------------------------------------------------
# 5. CONSULTA SQL GENERAL
# --------------------------------------------------

def consultar_serie(con, paises, indicador, anos):

    placeholders_paises = ",".join("?" for _ in paises)
    placeholders_anos = ",".join("?" for _ in anos)

    sql = f"""
        SELECT
            country,
            country_code,
            indicator,
            indicator_code,
            year,
            value,
            unit,
            source,
            base_year
        FROM world_bank
        WHERE country_code IN ({placeholders_paises})
          AND indicator_code = ?
          AND year IN ({placeholders_anos})
          AND value IS NOT NULL
        ORDER BY country, year
    """

    parametros = [
        *paises,
        indicador["code"],
        *anos
    ]

    return con.execute(sql, parametros).fetchall()


# --------------------------------------------------
# 6. PRESENTAR RESULTADOS
# --------------------------------------------------

def formatear_numero(valor):
    return (
        f"{valor:,.2f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def responder_datos_economicos(pregunta):
    """
    Devuelve None cuando la pregunta no es numerica.

    Si es numerica pero no podemos resolverla
    con una serie verificada, devuelve REFUSAL.
    """

    texto = normalizar(pregunta)

    terminos_numericos = [
        "pib", "gdp", "inflacion",
        "desempleo", "tasa de paro",
        "poblacion", "habitantes",
        "producto interior bruto",
        "unemployment"
    ]

    if not any(t in texto for t in terminos_numericos):
        return None

    # Solo responder aqui cuando se soliciten cifras.
    # Preguntas causales siguen hacia el RAG documental.
    preguntas_explicativas = [
        "por que", "causas", "factores",
        "explica", "consecuencias", "que provoco"
    ]

    if any(t in texto for t in preguntas_explicativas):
        return None

    with conectar() as con:
        paises_db, indicadores_db = cargar_catalogo(con)

        paises = detectar_paises(pregunta, paises_db)
        indicador = detectar_indicador(pregunta, indicadores_db)
        anos = detectar_anos(pregunta)

        if not paises or not indicador or not anos:
            return REFUSAL

        if len(paises) > 5:
            return REFUSAL

        filas = consultar_serie(
            con, paises, indicador, anos
        )

    if not filas:
        return REFUSAL

    # Comprobar que tenemos todos los datos solicitados.
    valores = {
        (fila[1], fila[4]): fila[5]
        for fila in filas
    }

    if any(
        (pais, ano) not in valores
        for pais in paises
        for ano in anos
    ):
        return REFUSAL

    lineas = [
        f"Indicador: {indicador['name']}",
        f"Unidad: {indicador['unit']}",
        ""
    ]

    nombres = {
        codigo: nombre
        for codigo, nombre in paises_db
    }

    for pais in paises:
        lineas.append(f"{nombres.get(pais, pais)} ({pais})")

        for ano in anos:
            valor = valores[(pais, ano)]
            lineas.append(
                f"  {ano}: {formatear_numero(valor)}"
            )

        if len(anos) == 2:
            inicial = valores[(pais, anos[0])]
            final = valores[(pais, anos[1])]

            diferencia = final - inicial

            lineas.append(
                "  Diferencia: "
                f"{formatear_numero(diferencia)}"
            )

            if inicial != 0:
                variacion = diferencia / abs(inicial) * 100

                # Para niveles como PIB o poblacion.
                # No es apropiado aplicarlo a tasas (%).
                if "%" not in indicador["unit"]:
                    lineas.append(
                        f"  Variacion porcentual: {variacion:+.2f}%"
                    )
                else:
                    lineas.append(
                        "  Cambio en puntos porcentuales: "
                        f"{diferencia:+.2f}"
                    )

        lineas.append("")

    lineas.extend([
        "Fuente: World Bank",
        f"Codigo: {indicador['code']}",
        f"Unidad original: {indicador['unit']}"
    ])

    return "\n".join(lineas)


# Alias para conservar compatibilidad con el RAG.
def responder_pib(pregunta):
    return responder_datos_economicos(pregunta)


if __name__ == "__main__":
    pruebas = [
        "Dame el PIB de España de 2020 y comparalo con 5 años atras",
        "Compara el PIB de Francia y Alemania en 2015",
        "Como evoluciono el PIB real de España entre 2015 y 2020",
        "Dame la inflacion de España en 2020"
    ]

    for pregunta in pruebas:
        print("\n" + "=" * 70)
        print("PREGUNTA:", pregunta)
        print("RESPUESTA:")
        print(responder_datos_economicos(pregunta))
