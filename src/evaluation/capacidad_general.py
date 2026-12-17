"""Referencia inicial de solo lectura. Ejecutar con python -m src.evaluation.capacidad_general."""
from datetime import datetime
import json
import sqlite3
from contextlib import closing

from src import rag_documental as rag
from src import temporal_analysis as temporal
from src.api.main import app
from src.consultas_economicas import conectar, formatear_numero


ROOT = rag.ROOT
OUT = ROOT / "data/evaluation/capacidad_general"
REPORT = ROOT / "docs/capacidad_general_rag.md"
START, END = 1900, 2026
YEARS = list(range(START, END + 1))
LABELS = {
    "maddison_gdp_per_capita": "Maddison · PIB por habitante",
    "maddison_population": "Maddison · población",
    "un_population": "ONU · población",
    "world_bank": "Banco Mundial",
    "un_national_accounts": "ONU · cuentas nacionales",
    "un_other_national_accounts": "ONU · otras cuentas nacionales",
    "imf": "FMI",
    "world_bank_staging": "Banco Mundial · ampliación experimental",
}


def year_coverage(con, source):
    """Un año cuenta cuando existe al menos un valor numérico en esa fuente."""
    if source == "un_population":
        columns = con.execute("""
            SELECT indicator_code FROM un_population_indicators
            WHERE indicator_code IN (SELECT column_name FROM information_schema.columns
                                     WHERE table_name='un_population' AND table_schema='main')
        """).fetchall()
        table, status = "un_population", "data_status"
        values = [name for name, in columns if name.isidentifier()]
    else:
        spec = temporal.SOURCE_SPECS[source]
        table, status, values = spec.table, spec.status_column, [spec.value_column]
    if not values:
        raise ValueError(f"No hay indicadores identificables en {source}")
    present = " OR ".join(f'isfinite(TRY_CAST("{col}" AS DOUBLE))' for col in values)
    state = f"coalesce({status}, 'unknown')" if status else "'unspecified'"
    rows = con.execute(f"""
        SELECT DISTINCT year, {state} FROM "{table}"
        WHERE year BETWEEN ? AND ? AND ({present}) ORDER BY 1, 2
    """, [START, END]).fetchall()
    years = sorted({int(year) for year, _ in rows})
    return dict(years=years, missing=[y for y in YEARS if y not in years],
                end_status=[s for year, s in rows if int(year) == END])


def describe_period(sources):
    labels = {"actual": "observado", "projection": "proyección", "estimate": "estimación",
              "unknown": "desconocido", "unspecified": "sin clasificar",
              "not_provided_by_api": "sin clasificar"}
    lines = [f"**Periodo de estudio {START}–{END} · {len(YEARS)} años**", "",
             f"| Fuente | Primer y último año con valor | Años con datos | Estado en {END} |",
             "|---|---|---:|---|"]
    for key, name in LABELS.items():
        if key not in sources:
            lines.append(f"| {name} | Base ausente | — | — |")
            continue
        years = sources[key]["years"]
        span = f"{years[0]}–{years[-1]}" if years else "—"
        state = ", ".join(labels.get(s, s) for s in sources[key]["end_status"])
        lines.append(f"| {name} | {span} | {len(years)} | {state or 'sin valor'} |")
    combined = {y for s in sources.values() for y in s["years"]}
    gaps = ", ".join(str(y) for y in YEARS if y not in combined)
    lines.extend(["", f"Años con algún valor en las fuentes revisadas, incluidas proyecciones y estimaciones: "
                  f"{len(combined)}/{len(YEARS)}. Años sin valores: {gaps or 'ninguno'}.",
                  "La disponibilidad varía por país e indicador. Las series se cuentan por separado, sin interpolar ni concatenar."])
    return lines


def inventory():
    """Cuenta registros lógicos del catálogo de Chroma sin inicializar su servidor."""
    for path in sorted((ROOT / "databases").glob("vector*/chroma.sqlite3")):
        if "backup" in path.parent.name:
            continue
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            for name, dim, count, docs, pages in db.execute("""
                SELECT c.name, c.dimension, count(DISTINCT e.id),
                       count(DISTINCT CASE WHEN m.key='document' THEN m.string_value END),
                       count(DISTINCT CASE WHEN m.key='page_id'
                                      THEN coalesce(m.int_value, m.string_value) END)
                FROM collections c LEFT JOIN segments s
                  ON s.collection=c.id AND upper(s.scope)='METADATA'
                LEFT JOIN embeddings e ON e.segment_id=s.id
                LEFT JOIN embedding_metadata m ON m.id=e.id AND m.key IN ('page_id','document')
                GROUP BY c.id, c.name, c.dimension ORDER BY c.name
            """):
                yield dict(folder=path.parent.name, collection=name, dimension=dim,
                           records=count, document_labels=docs, wiki_ids=pages)


def baseline():
    # Casos de desarrollo. Las referencias salen de SQL y no de las respuestas.
    cases = [
        ("¿Cuál es el PIB de Kazajistán?", "KAZ", "NY.GDP.MKTP.CD", None),
        ("Dime el PIB de Kazakhstan", "KAZ", "NY.GDP.MKTP.CD", None),
        ("¿A cuánto asciende el PIB de Portugal?", "PRT", "NY.GDP.MKTP.CD", None),
        ("¿Cuál fue el PIB real de Suecia en 2003?", "SWE", "NY.GDP.MKTP.KD", 2003),
        ("¿Cuánto creció el PIB de Corea del Sur en 1998?", "KOR", "NY.GDP.MKTP.KD.ZG", 1998),
        ("¿Cuál fue la inflación de México en 1995?", "MEX", "FP.CPI.TOTL.ZG", 1995),
        ("Dame el PIB nominal de Canadá en 1987", "CAN", "NY.GDP.MKTP.CD", 1987),
        ("¿Cuál era la tasa de paro de Italia en 2017?", "ITA", "SL.UEM.TOTL.ZS", 2017),
    ]
    with conectar() as con:
        for question, iso, code, year in cases:
            ref = con.execute("""
                SELECT year, value, unit FROM world_bank
                WHERE country_code=? AND indicator_code=? AND value IS NOT NULL
                  AND (? IS NULL OR year=?) ORDER BY year DESC LIMIT 1
            """, [iso, code, year, year]).fetchone()
            lookup = rag.lookup_text(question)
            route = rag.needs_series(question)
            source = rag.numeric_source(lookup, rag.get_numeric_evidence(lookup)) if route else None
            evidence = source["text"] if source else ""
            matched = bool(ref and f"({iso})" in evidence and f"Codigo: {code}" in evidence
                           and f"Unidad: {ref[2]}" in evidence
                           and f"{ref[0]}: {formatear_numero(ref[1])}" in evidence)
            yield dict(question=question, country=iso, indicator=code, sql=ref,
                       numeric_route=route, evidence=evidence, matched=matched if ref else None)


def chart_check(client):
    question = f"Gráfica del PIB real de Francia entre {START} y {END}"
    response = client.post("/api/visualize", json={"question": question})
    data = response.get_json(silent=True) or {}
    with conectar() as con:
        ref = con.execute("""
            SELECT year, value, unit FROM world_bank
            WHERE country_code='FRA' AND indicator_code='NY.GDP.MKTP.KD'
              AND year BETWEEN ? AND ? AND value IS NOT NULL ORDER BY year
        """, [START, END]).fetchall()
    by_year = {int(year): value for year, value, _ in ref}
    series = data.get("datasets", [])
    ok = (response.status_code == 200 and 0 < len(ref) == len(by_year) and len(series) == 1
          and data.get("indicator") == "NY.GDP.MKTP.KD"
          and data.get("years") == YEARS
          and data.get("unit") == ref[0][2]
          and series[0].get("data") == [by_year.get(y) for y in YEARS])
    return dict(question=question, http=response.status_code, matched=ok,
                sql=ref, datasets=series, indicator=data.get("indicator"))


def main():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / (stamp + ".json")
    print("Leyendo catálogos de Chroma y datos de DuckDB...", flush=True)
    stores = list(inventory())
    with conectar() as con:
        sources = {key: year_coverage(con, key) for key in LABELS if key != "world_bank_staging"}
        coverage = con.execute("""
            SELECT count(DISTINCT country_code), count(DISTINCT indicator_code),
                   min(year), max(year) FROM world_bank WHERE value IS NOT NULL
        """).fetchone()
    if temporal.STAGING_DB_PATH.is_file():
        with temporal.connect_staging_readonly() as con:
            sources["world_bank_staging"] = year_coverage(con, "world_bank_staging")
    period = describe_period(sources)
    print("\n".join(period), flush=True)
    cases = list(baseline())
    with app.test_client() as client:
        default = client.get("/api/health").get_json()["collection"]
        chart = chart_check(client)
    result = dict(timestamp=stamp, default_collection=default, catalogs=stores,
                  study_period=[START, END], coverage_by_source=sources,
                  world_bank=coverage, development=cases, chart=chart)
    with target.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    hits = sum(x["matched"] is True for x in cases)
    applicable = sum(x["matched"] is not None for x in cases)
    lines = [
        "# Economic History AI · Diagnóstico inicial" if not REPORT.exists() else "## Nueva medición",
        "", f"Registro local {stamp}. [Resultados desglosados](../{target.relative_to(ROOT).as_posix()}).",
        "", f"Flask recién importado usa {default}. Una instancia abierta con --build puede usar otra colección.",
        "DuckDB aporta series y cálculos. Chroma, BM25, RRF y el reranker seleccionan documentos.",
        "Claude redacta y verifica en el flujo generativo. Esta medición se detiene antes de la generación.",
        "", "### Cobertura local", "", *period, "",
        f"Banco Mundial · {coverage[0]} entidades, {coverage[1]} indicadores, {coverage[2]}–{coverage[3]}.",
        "Los extremos globales no garantizan continuidad por serie.", "",
        "| Colección | Dimensiones | Registros lógicos | Nombres distintos | IDs Wikipedia |",
        "|---|---:|---:|---:|---:|",
        *[f"| {s['collection']} | {s['dimension']} | {s['records']} | {s['document_labels']} | {s['wiki_ids']} |"
          for s in stores],
        "", "Recuento del catálogo SQLite. No comprueba el índice vectorial ni presupone que todo documento tenga ID.",
        "", "### Desarrollo", "",
        f"Coincidencias con SQL por país, indicador, año, unidad y valor formateado **{hits}/{applicable}**.",
        f"Gráfica de Flask · PIB real de Francia {START}–{END} · HTTP {chart['http']} · "
        f"coincidencia con SQL incluidos los años sin datos {chart['matched']}.",
        "", "| Pregunta | Resultado |", "|---|---|",
        *[f"| {c['question']} | { {True:'Coincide', False:'Revisar', None:'Sin referencia SQL'}[c['matched']] } |"
          for c in cases],
        "", "### Alcance y siguiente fase", "",
        "Se añade una medición repetible sin cambios en el motor. La muestra es de desarrollo.",
        "Revisar primero los desvíos de indicador, fecha o país. Comparar después los pasajes de V1 y la base piloto.",
        "La selección por expresiones y los catálogos parciales de países pueden perder paráfrasis.",
        "Quedan pendientes la evaluación reservada, citas, causalidad, rechazos, interfaz y comparación entre versiones.",
        "Este resultado no mide la precisión de las respuestas finales.", "",
    ]
    REPORT.parent.mkdir(exist_ok=True)
    with REPORT.open("a", encoding="utf-8") as file:
        file.write("\n" + "\n".join(lines) + "\n")
    for store in stores:
        print(store["collection"], store["records"])
    print("Coincidencias numéricas:", hits, "/", applicable)
    print("Gráfica de Flask frente a SQL:", chart["matched"])
    print(REPORT, target, sep="\n")


if __name__ == "__main__":
    main()
