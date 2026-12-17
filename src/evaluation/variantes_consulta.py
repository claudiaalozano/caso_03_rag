"""Muestra de desarrollo. Compara la interpretación con DuckDB antes de redactar."""
from datetime import datetime
from http.client import HTTPConnection, HTTPException
import json
import re

from .capacidad_general import OUT, REPORT, ROOT, app, conectar, formatear_numero, rag


# La referencia es la serie solicitada, nunca una respuesta escrita a mano.
# (grupo, país, indicador, año o intervalo, tres paráfrasis)
GROUPS = [
    ("último PIB", "CHL", "NY.GDP.MKTP.CD", None, [
        "¿Cuál es el PIB nominal de Chile?",
        "Dime el PIB chileno a precios corrientes.",
        "¿En cuánto se sitúa el producto interior bruto nominal de Chile?",
    ]),
    ("PIB real", "AUS", "NY.GDP.MKTP.KD", 1992, [
        "PIB real de Australia en 1992",
        "¿Cuál fue el producto interno bruto australiano a precios constantes en 1992?",
        "En 1992, ¿cuál era el PIB de Australia en términos reales?",
    ]),
    ("crecimiento", "BRA", "NY.GDP.MKTP.KD.ZG", 2015, [
        "¿Cuánto cayó el PIB de Brasil en 2015?",
        "¿Qué variación anual tuvo el PIB brasileño en 2015?",
        "Dame la tasa de crecimiento del PIB de Brasil en 2015.",
    ]),
    ("inflación", "POL", "FP.CPI.TOTL.ZG", 2004, [
        "Inflación de Polonia en 2004",
        "¿Cuál fue la tasa de inflación polaca en 2004?",
        "En Polonia, ¿cuánto subieron los precios al consumidor en 2004?",
    ]),
    ("empleo", "IRL", "SL.UEM.TOTL.ZS", 2012, [
        "Tasa de paro de Irlanda en 2012",
        "¿Qué desempleo registró Irlanda en 2012?",
        "¿Qué porcentaje de la población activa irlandesa estaba en paro en 2012?",
    ]),
    ("PIB por habitante", "JPN", "NY.GDP.PCAP.KD", 1975, [
        "PIB per cápita real de Japón en 1975 según el Banco Mundial",
        "PIB por habitante de Japón a precios constantes en 1975 según el Banco Mundial",
        "Según el Banco Mundial, ¿cuál fue el PIB real por persona de Japón en 1975?",
    ]),
    ("mixta", "MEX", "NY.GDP.MKTP.KD.ZG", 1995, [
        "¿Cuánto cayó el PIB de México en 1995 y por qué?",
        "¿Por qué cayó el PIB de México en 1995 y cuánto cayó el PIB de México en 1995?",
        "¿Cuál fue el crecimiento del PIB mexicano en 1995? ¿Qué factores lo explican?",
    ]),
    ("mixta", "GBR", "FP.CPI.TOTL.ZG", 2022, [
        "¿Cuál fue la inflación del Reino Unido en 2022 y qué factores la explican?",
        "¿Qué explica la inflación británica de 2022 y cuál fue la inflación del Reino Unido en 2022?",
        "Dame la inflación del Reino Unido en 2022 y explica sus causas.",
    ]),
    ("gráfica", "ITA", "NY.GDP.MKTP.KD", (1965, 1974), [
        "Gráfica del PIB real de Italia entre 1965 y 1974",
        "Representa el PIB italiano a precios constantes de 1965 a 1974.",
        "Dibuja el producto interior bruto real de Italia desde 1965 hasta 1974.",
    ]),
    ("gráfica", "CAN", "FP.CPI.TOTL.ZG", (2007, 2012), [
        "Muéstrame la inflación de Canadá entre 2007 y 2012",
        "Evolución de la inflación canadiense de 2007 a 2012",
        "Traza la tasa de inflación de Canadá desde 2007 hasta 2012.",
    ]),
]


def health(port):
    # Solo localhost. No se siguen redirecciones ni se envían preguntas.
    conn = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET", "/api/health")
        response = conn.getresponse()
        if response.status != 200:
            return f"HTTP {response.status}"
        payload = json.loads(response.read(4096))
        if isinstance(payload, dict) and payload.get("status") == "ok":
            return payload.get("collection") or "sin colección declarada"
        return "respuesta inesperada"
    except (OSError, HTTPException, ValueError):
        return "sin respuesta válida"
    finally:
        conn.close()


def reference(con, iso, code, period):
    start, end = period if isinstance(period, tuple) else (period, period)
    rows = con.execute("""
        SELECT country, year, value, unit FROM world_bank
        WHERE country_code=? AND indicator_code=? AND value IS NOT NULL
          AND year BETWEEN ? AND ? ORDER BY year
    """, [iso, code, start or 1900, end or 2026]).fetchall()
    return rows[-1:] if period is None else rows


def inspect_case(client, group, iso, code, period, ref, question):
    if not ref:
        return "sin referencia SQL", None
    if group == "gráfica":
        response = client.post("/api/visualize", json={"question": question})
        data = response.get_json(silent=True) or {}
        years = list(range(period[0], period[1] + 1))
        expected = {year: value for _, year, value, _ in ref}
        datasets = data.get("datasets", [])
        if response.status_code != 200:
            return f"HTTP {response.status_code}", data
        ok = (data.get("entities") == [ref[0][0]] and data.get("indicator") == code
              and data.get("years") == years and data.get("unit") == ref[0][3]
              and len(datasets) == 1 and datasets[0]["data"] == [expected.get(y) for y in years])
        return ("OK" if ok else "serie distinta"), datasets

    parts = rag.split_mixed_question(question)
    lookup = rag.lookup_text(parts[0] if parts else question)
    trace = dict(parts=parts, lookup=lookup)
    if bool(parts) != (group == "mixta"):
        return "descomposición", trace
    if not rag.needs_series(parts[0] if parts else question):
        return "ruta no numérica", trace
    evidence = rag.get_numeric_evidence(lookup)
    trace["evidence"] = evidence
    if not evidence or evidence == rag.REFUSAL:
        return "sin serie", trace
    if not rag.numeric_source(lookup, evidence):
        return "validación numérica", trace
    country, year, value, unit = ref[0]
    lines = {line.strip() for line in evidence.splitlines()}
    if f"Codigo: {code}" not in lines or f"Unidad: {unit}" not in lines:
        return "indicador o unidad", trace
    names = re.findall(r"^(.+) \(([A-Z]{3})\)$", evidence, re.M)
    if names != [(country, iso)]:
        return "país", trace
    values = re.findall(r"^[ \t]*(\d{4}):[ \t]*(.+)$", evidence, re.M)
    if values != [(str(year), formatear_numero(value))]:
        return "año o valor", trace
    return "OK", trace


def main():
    servers = {port: health(port) for port in (8000, 8001)}
    for port, name in servers.items():
        print(f"Puerto {port} · {name}", flush=True)
    results = []
    with conectar() as con, app.test_client() as client:
        for i, (group, iso, code, period, questions) in enumerate(GROUPS, 1):
            ref = reference(con, iso, code, period)
            for j, question in enumerate(questions, 1):
                try:
                    status, trace = inspect_case(client, group, iso, code, period, ref, question)
                except Exception as error:
                    status, trace = "error técnico", type(error).__name__
                results.append(dict(group=i, kind=group, variant=j, question=question,
                                    country=iso, indicator=code, period=period, reference=ref,
                                    status=status, trace=trace))
                if status != "OK":
                    print(f"{i}.{j} · {status} · {question}", flush=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"variantes_{stamp}.json"
    with path.open("x", encoding="utf-8") as file:
        json.dump(dict(servers=servers, development=results), file, ensure_ascii=False, indent=2)
    passed = sum(row["status"] == "OK" for row in results)
    complete = sum(all(row["status"] == "OK" for row in results if row["group"] == i)
                   for i in range(1, len(GROUPS) + 1))
    summary = (f"Formulaciones coincidentes {passed}/{len(results)}. "
               f"Grupos con todas sus variantes correctas {complete}/{len(GROUPS)}.")
    print(summary)
    print(path)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open("a", encoding="utf-8") as report:
        report.write(f"\n## Paráfrasis de desarrollo · {stamp}\n\n{summary}\n\n"
                     f"[Detalle por pregunta](../{path.relative_to(ROOT).as_posix()}). "
                     "Se comparan las filas del Banco Mundial con la evidencia numérica. "
                     "En las mixtas se revisan la separación y el dato. Las gráficas se contrastan "
                     "con el JSON de Flask. La recuperación documental y la redacción quedan fuera. "
                     "Los puertos solo se consultan para identificar las colecciones.\n")


if __name__ == "__main__":
    main()
