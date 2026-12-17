
from pathlib import Path
import json
import re
import unicodedata

import duckdb


ROOT = Path(__file__).resolve().parents[2]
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
    "kazajistan": "KAZ",
    "kazajstan": "KAZ",
    "kazakstan": "KAZ",
    "malasia": "MYS",
    "uzbekistan": "UZB",
    "kirguistan": "KGZ",
    "tayikistan": "TJK",
    "turkmenistan": "TKM",
}

# Unicode CLDR 49, nombres de territorios en español y códigos ISO 3166-1.
# Fuente: https://github.com/unicode-org/cldr-json (licencia en UNICODE_LICENSE.txt).
# Los nombres locales complementan los alias del proyecto.
_nombres_cldr = json.loads((Path(__file__).with_name('country_names_es.json')).read_text(encoding='utf-8'))
for _nombre, _codigo in _nombres_cldr.items():
    _alias = ''.join(c for c in unicodedata.normalize('NFKD', _nombre.lower())
                     if not unicodedata.combining(c))
    PAISES_ES.setdefault(_alias, _codigo)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )


# Mismo vocabulario para la consulta puntual y las gráficas. Las claves son
# raíces lingüísticas, independientes de los años y de las series disponibles.
GENTILICIOS = {
    "espanol": "espana", "aleman": "alemania", "frances": "francia",
    "portugues": "portugal", "italian": "italia", "britanic": "reino unido",
    "estadounidense": "estados unidos", "japones": "japon", "mexican": "mexico",
    "brasilen": "brasil", "canadiense": "canada", "australian": "australia",
    "rus": "rusia", "chilen": "chile", "colombian": "colombia", "peruan": "peru",
    "argentin": "argentina", "polac": "polonia", "suiz": "suiza", "irlandes": "irlanda",
    "chin": "china", "suec": "suecia", "norueg": "noruega", "turc": "turquia",
    "neerlandes": "paises bajos", "grieg": "grecia",
}
PATRON_GENTILICIO = re.compile(
    r"\b(" + "|".join(GENTILICIOS) + r")(?:a|o|as|os|es|s)?\b"
)


def texto_economico(pregunta):
    """Normaliza la consulta para buscar datos sin modificar la pregunta original."""
    texto = " ".join(normalizar(pregunta).split())
    # Un gentilicio puede formar parte del nombre de otro territorio, como
    # Polinesia Francesa o Islas Turcas y Caicos. Preservar el nombre completo.
    territorios = [m.span() for alias in PAISES_ES if ' ' in alias
                   for m in re.finditer(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', texto)]
    texto = PATRON_GENTILICIO.sub(
        lambda m: m.group() if any(a <= m.start() and m.end() <= b for a, b in territorios)
        else GENTILICIOS[m[1]], texto)
    texto = re.sub(r"\bproducto (?:interno|interior) bruto\b", "pib", texto)
    # La base de precios y el denominador pueden expresarse en distinto orden.
    texto = re.sub(r"\b(pib|gdp) (real|nominal|a precios (?:constantes|corrientes)) "
                   r"(?:por (?:persona|habitante)|per capita)\b", r"\1 per capita \2", texto)
    # La tasa de paro usa la población activa como denominador. No convertir
    # una consulta de número de desempleados en una tasa.
    if (re.search(r"\b(?:porcentaje|proporcion|tasa)\b", texto)
            and re.search(r"\b(?:en paro|desemplead[oa]s?|sin empleo|desempleo)\b", texto)):
        texto = texto.replace("poblacion activa", "fuerza laboral")
        texto = re.sub(r"\b(?:en paro|desemplead[oa]s?|sin empleo)\b", "desempleo", texto)
    # Una variación del IPC en un año es distinta del nivel del índice.
    if (re.search(r"\b(?:subieron|bajaron|aumentaron|variaron|variacion|aumento|subida|alza)\b", texto)
            and not re.search(r"\b(?:mes|mensual|trimestr\w*|acumulad\w*|subyacente|indice base)\b", texto)
            and (len(re.findall(r"\b(?:19|20)\d{2}\b", texto)) == 1
                 or re.search(r"\b(?:anual|interanual)\b", texto))):
        texto = re.sub(r"\bprecios (?:al consumidor|de consumo)\b", "inflacion", texto)
    return texto


def pide_crecimiento_pib(texto):
    return bool(re.search(
        r"\b(?:(?:crecimiento|variacion)(?: (?:anual|interanual))?"
        r"(?: del?| (?:que )?(?:tuvo|registro|experimento) el)?|"
        r"(?:crecio|cayo|aumento|disminuyo|se contrajo) el) (?:pib|gdp)\b"
        r"|\bgdp growth\b", texto))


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
    texto = texto_economico(pregunta)

    disponibles = {
        codigo for codigo, nombre in paises
    }

    encontrados = set()
    coincidencias = []
    candidatos = [(nombre, codigo) for nombre, codigo in PAISES_ES.items() if codigo in disponibles]
    candidatos += [(normalizar(nombre), codigo) for codigo, nombre in paises]
    for nombre, codigo in candidatos:
        for match in re.finditer(r'(?<!\w)' + re.escape(nombre) + r'(?!\w)', texto):
            coincidencias.append((match.start(), match.end(), codigo))
    # Un nombre largo como Guinea Ecuatorial no debe seleccionar también Guinea.
    for inicio, fin, codigo in coincidencias:
        if not any(a <= inicio and b >= fin and (a, b) != (inicio, fin)
                   for a, b, _ in coincidencias):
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
    texto = texto_economico(pregunta)

    # Codigos conocidos del Banco Mundial.
    # Siempre verificamos que existan en nuestra tabla.
    if re.search(r"\b(?:pib|gdp)\b", texto):
        if (re.search(r"\b(?:real(?:es)?|constantes?)\b", texto)
                and re.search(r"\b(?:nominal(?:es)?|corrientes?)\b", texto)):
            return None
        if pide_crecimiento_pib(texto) and re.search(
                r"\b(?:por persona|por habitante|per capita|nominal|corrientes?|ppa|ppp)\b", texto):
            return None
    if any(x in texto for x in [
        "pib per capita", "pib por habitante",
        "pib por persona", "gdp per capita"
    ]):
        codigo = (
            "NY.GDP.PCAP.KD"
            if "constante" in texto or "real" in texto
            else "NY.GDP.PCAP.CD"
        )

    elif pide_crecimiento_pib(texto):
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


def pide_ultimo_dato(pregunta):
    """Solo peticiones de nivel actual sin año, periodo relativo ni previsión."""
    texto = " ".join(normalizar(pregunta).strip(" ¿?.").split())
    if re.search(r"\d|\b(antes|despues|durante|desde|hasta|pasad\w*|anterior|"
                 r"proxim\w*|futur\w*|prev\w*|proyec\w*|estimad\w*|histor\w*|"
                 r"fmi|onu|maddison|ppa|ppp|paridad|trimestr\w*|gobiernos?|"
                 r"deuda|exportaciones|importaciones|porcentaje|respecto|compara\w*|"
                 r"crecimiento|variacion|explica\w*|causas?|impacto|efectos?|consecuencias?|"
                 r"evolucion|guerra|crisis|por que|siglo|decada|entre|pandemia|regional|"
                 r"ayer|hace|reciente\w* anos|este ano|ese ano|el ano en curso|"
                 r"moneda local|tenge\w*|pesos?|rublos?|yuanes?|yenes?|rupias?)\b", texto):
        return False
    return bool(re.match(
        r"(?:(?:cual es|cual fue|cuanto es|cuanto fue|a cuanto asciende|dame|dime|indicame|cuanto vale|que|"
        r"(?:en )?cuanto (?:se situa|se situo|esta|se cifra|representa)) )?"
        r"(?:(?:el|la) )?(?:(?:ultimo (?:(?:dato|valor) (?:disponible )?del? )?|actual ))?"
        r"(?:pib|gdp|inflacion|desempleo|tasa de paro|producto interior bruto)\b", texto))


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

    texto = texto_economico(pregunta)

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
        if (not anos and indicador and len(paises) == 1 and pide_ultimo_dato(pregunta)):
            ultimo = con.execute("""
                SELECT MAX(year) FROM world_bank
                WHERE country_code = ? AND indicator_code = ? AND value IS NOT NULL
            """, [paises[0], indicador["code"]]).fetchone()[0]
            if ultimo is not None:
                anos = [ultimo]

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
