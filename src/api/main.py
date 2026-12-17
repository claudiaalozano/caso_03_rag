"""Servidor local de Economic History AI. Ejecutar python -m src.api.main."""
from pathlib import Path
import os

from flask import Flask, request

from . import backend
from src.economics import temporal_analysis as temporal

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
MAX_BODY = 12 * 1024
app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
app.config.update(MAX_CONTENT_LENGTH=MAX_BODY, TRUSTED_HOSTS=["localhost", "127.0.0.1"])


def format_temporal_number(value):
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'; base-uri 'none'; "
        "object-src 'none'; form-action 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/health")
def health():
    from src.rag.llm import settings
    config = settings()
    return {"status": "ok", "collection": backend.rag.COLLECTION_NAME,
            "llm_provider": config.provider, "llm_model": config.model}


@app.errorhandler(413)
def too_large(error):
    return {"error": "Petición demasiado grande."}, 413


@app.post("/api/question")
def ask():
    if request.mimetype != "application/json":
        return {"error": "Se requiere JSON."}, 415
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"question"}:
        return {"error": "Se requiere una sola pregunta."}, 422
    question = data["question"]
    if not isinstance(question, str) or not 0 < len(question.strip()) <= backend.MAX_QUESTION:
        return {"error": f"Escribe una pregunta de hasta {backend.MAX_QUESTION} caracteres."}, 422
    try:
        return backend.answer(question.strip())
    except Exception as error:
        # No registrar la pregunta, los mensajes del proveedor ni las credenciales.
        app.logger.warning("Consulta fallida (%s)", type(error).__name__)
        return {"error": "No se pudo completar la consulta. Inténtalo de nuevo."}, 503


@app.post("/api/series")
def series():
    """Return a source-selected time series and optional deterministic metrics."""
    if request.mimetype != "application/json":
        return {"error": "Se requiere JSON."}, 415
    data = request.get_json(silent=True)
    allowed = {
        "source", "entity", "entities", "indicator", "start_year", "end_year",
        "unit", "variant", "calculations", "event_year", "before_years",
        "after_years", "values_are_growth_rates",
        "include_non_actual",
    }
    if not isinstance(data, dict) or set(data) - allowed:
        return {"error": "La solicitud contiene campos no admitidos."}, 422
    if not {"source", "indicator", "start_year", "end_year"}.issubset(data):
        return {"error": "Faltan la fuente, el indicador o los años."}, 422
    entities = data.get("entities")
    entity = data.get("entity")
    if (entities is None) == (entity is None):
        return {"error": "Indica una entidad o una lista de entidades, no ambas."}, 422
    if entities is not None and (not isinstance(entities, list) or not 2 <= len(entities) <= 5 or any(not isinstance(item, str) or not item or len(item) > 120 for item in entities)):
        return {"error": "La comparación admite entre 2 y 5 entidades válidas."}, 422
    if entity is not None and (not isinstance(entity, str) or not entity or len(entity) > 120):
        return {"error": "La entidad no es válida."}, 422
    if not isinstance(data["source"], str) or not isinstance(data["indicator"], str):
        return {"error": "La fuente y el indicador deben ser texto."}, 422
    start, end = data["start_year"], data["end_year"]
    if any(not isinstance(year, int) or isinstance(year, bool) for year in (start, end)) or not (1 <= start <= end <= 2101) or end - start > 300:
        return {"error": "El rango de años no es válido."}, 422
    calculations = data.get("calculations", [])
    allowed_calculations = {"year_over_year", "cumulative_change", "cagr", "expansions_contractions", "summary_statistics", "before_after"}
    if not isinstance(calculations, list) or any(item not in allowed_calculations for item in calculations):
        return {"error": "Se solicitó un cálculo no admitido."}, 422
    if "values_are_growth_rates" in data and not isinstance(data["values_are_growth_rates"], bool):
        return {"error": "values_are_growth_rates debe ser booleano."}, 422
    if "include_non_actual" in data and not isinstance(data["include_non_actual"], bool):
        return {"error": "include_non_actual debe ser booleano."}, 422
    if "before_after" in calculations and (not isinstance(data.get("event_year"), int) or isinstance(data.get("event_year"), bool)):
        return {"error": "before_after requiere event_year entero."}, 422
    for key in ("before_years", "after_years"):
        if key in data and (not isinstance(data[key], int) or isinstance(data[key], bool) or data[key] < 1 or data[key] > 100):
            return {"error": f"{key} debe ser un entero entre 1 y 100."}, 422
    if data.get("unit") is not None and (not isinstance(data["unit"], str) or len(data["unit"]) > 160):
        return {"error": "La unidad no es válida."}, 422
    if data.get("variant") is not None and (not isinstance(data["variant"], str) or len(data["variant"]) > 60):
        return {"error": "La variante no es válida."}, 422

    try:
        connection = temporal.connect_staging_readonly() if data["source"] == "world_bank_staging" else temporal.connect_readonly()
        try:
            query_args = {
                "source": data["source"], "indicator": data["indicator"],
                "start_year": start, "end_year": end, "unit": data.get("unit"),
                "variant": data.get("variant"),
                "include_non_actual": data.get("include_non_actual", True),
            }
            result = (temporal.query_comparison(connection, entities=entities, **query_args)
                      if entities is not None
                      else temporal.query_series(connection, entity=entity, **query_args))
        finally:
            connection.close()

        def add_calculations(item):
            observations = item["observations"]
            metrics = {}
            for calculation in calculations:
                if calculation == "year_over_year":
                    metrics[calculation] = temporal.year_over_year(observations)
                elif calculation == "cumulative_change":
                    metrics[calculation] = temporal.cumulative_change(observations)
                elif calculation == "cagr":
                    metrics[calculation] = temporal.cagr(observations)
                elif calculation == "expansions_contractions":
                    metrics[calculation] = temporal.expansions_contractions(
                        observations, values_are_growth_rates=data.get("values_are_growth_rates", False))
                elif calculation == "summary_statistics":
                    metrics[calculation] = temporal.summary_statistics(observations)
                elif calculation == "before_after":
                    metrics[calculation] = temporal.compare_periods(
                        observations, data["event_year"], data.get("before_years", 5), data.get("after_years", 5))
            item["calculations"] = metrics

        if "series" in result:
            for item in result["series"]:
                add_calculations(item)
        else:
            add_calculations(result)
        return result
    except ValueError as error:
        app.logger.info("Consulta temporal rechazada (%s)", type(error).__name__)
        return {"error": "No se pudo validar la selección temporal o sus unidades."}, 422
    except Exception as error:
        app.logger.warning("Consulta temporal fallida (%s)", type(error).__name__)
        return {"error": "No se pudo consultar la serie temporal."}, 503


@app.post("/api/visualize")
def visualize():
    """Interpret a bounded chart request, then return only observed DuckDB values."""
    if request.mimetype != "application/json":
        return {"error": "Se requiere JSON."}, 415
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"question"}:
        return {"error": "Se requiere una pregunta de serie temporal."}, 422
    question = data["question"]
    if not isinstance(question, str) or not 0 < len(question.strip()) <= backend.MAX_QUESTION:
        return {"error": f"Escribe una pregunta de hasta {backend.MAX_QUESTION} caracteres."}, 422
    connection = None
    try:
        request_spec = temporal.classify_visualization_question(question.strip())
        if request_spec is None:
            return {"error": "La pregunta no solicita una gráfica temporal."}, 422
        source = request_spec["source"]
        connection = temporal.connect_staging_readonly() if source == "world_bank_staging" else temporal.connect_readonly()
        entities = temporal.resolve_visualization_entities(question, connection, source)
        if request_spec["end_year"] is None:
            latest_years = [temporal.latest_available_year(
                connection, source=source, entity=entity["entity"],
                indicator=request_spec["indicator"], variant="Medium" if source == "un_population" else None,
            ) for entity in entities]
            request_spec["end_year"] = min(latest_years)
            if request_spec["end_year"] < request_spec["start_year"]:
                raise ValueError("No observations are available after the requested start year")
        query_args = {
            "source": source, "indicator": request_spec["indicator"],
            "start_year": request_spec["start_year"], "end_year": request_spec["end_year"],
        }
        result = (temporal.query_comparison(connection, entities=[item["entity"] for item in entities], **query_args)
                  if len(entities) > 1
                  else temporal.query_series(connection, entity=entities[0]["entity"], **query_args))
        series_items = result.get("series", [result])
        if any(isinstance(item.get(key), list) for item in [result, *series_items] for key in ("unit", "base")):
            raise ValueError("Series unit or base changes inside selected period")
        if any(any("More than one row per year" in warning for warning in item.get("warnings", [])) for item in series_items):
            raise ValueError("More than one series row matches a year")
        if not any(row.get("value") is not None for series_item in series_items for row in series_item["observations"]):
            raise ValueError("No observations are available for this entity, indicator and period")

        years = list(range(request_spec["start_year"], request_spec["end_year"] + 1))
        datasets = []
        summaries = []
        warnings = []
        for item in series_items:
            by_year = {int(row["year"]): row for row in item["observations"]}
            datasets.append({
                "label": item.get("entity_name", item["entity"]),
                "data": [by_year.get(year, {}).get("value") for year in years],
                "statuses": [by_year.get(year, {}).get("data_status") for year in years],
                "source": next((row.get("source") for row in item["observations"] if row.get("source")), None),
                "provenance": next((row.get("provenance") for row in item["observations"] if row.get("provenance")), None),
                "missing_years": item.get("missing_years", []),
                "warnings": item.get("warnings", []),
            })
            observed = [row for row in item["observations"] if row.get("value") is not None]
            first, last = observed[0], observed[-1]
            unit_value = item.get("unit")
            unit_text = f" {unit_value}" if unit_value else " (unidad no especificada por el proveedor)"
            metric_name = next((row.get("indicator_name") for row in observed if row.get("indicator_name")), request_spec["indicator"])
            sentence = f"{item.get('entity_name', item['entity'])}: {metric_name} fue {format_temporal_number(first['value'])}{unit_text} en {first['year']} y {format_temporal_number(last['value'])}{unit_text} en {last['year']}"
            rate_like = bool(unit_value and "%" in str(unit_value)) or request_spec["indicator"].endswith(".ZG")
            if not rate_like and first["value"] not in (0, None):
                variation = (last["value"] / first["value"] - 1) * 100
                sentence += f" (variación acumulada {format_temporal_number(variation)} %)"
            summaries.append(sentence + ".")
            warnings.extend(item.get("warnings", []))

        unit = result.get("unit")
        base = result.get("base")
        indicator_name = next((row.get("indicator_name") for item in series_items for row in item["observations"] if row.get("indicator_name")), request_spec["indicator"])
        if source == "un_population":
            population_columns = {row[0] for row in connection.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema='main' AND table_name='un_population'
            """).fetchall()}
            indicator_options = [
                {"code": code, "name": name, "unit": option_unit}
                for code, name, option_unit in connection.execute(
                    "SELECT indicator_code, indicator_name, unit FROM un_population_indicators ORDER BY indicator_name"
                ).fetchall() if code in population_columns
            ]
        else:
            table = "world_bank_expansion" if source == "world_bank_staging" else "world_bank"
            indicator_options = [
                {"code": code, "name": name, "unit": option_unit}
                for code, name, option_unit in connection.execute(
                    f"SELECT indicator_code, indicator, unit FROM {table} GROUP BY ALL ORDER BY indicator"
                ).fetchall()
            ]
        return {
            "chart_type": "bar" if len(years) == 1 or request_spec["chart_type"] == "bar" else "line",
            "title": indicator_name,
            "years": years,
            "datasets": datasets,
            "unit": unit,
            "base": base,
            "source": source,
            "indicator": request_spec["indicator"],
            "entities": [entity["entity"] for entity in entities],
            "variant": "Medium" if source == "un_population" else None,
            "indicator_options": indicator_options,
            "start_year": request_spec["start_year"],
            "end_year": request_spec["end_year"],
            "summary": " ".join(summaries),
            "warnings": list(dict.fromkeys(warnings)),
            "notes": ["Los huecos se representan como valores ausentes; no se interpolan.",
                      "Las variaciones antes/después describen cambios y no demuestran causalidad."],
        }
    except ValueError as error:
        app.logger.info("Gráfica temporal no disponible (%s)", type(error).__name__)
        return {"error": "No se pudo validar la selección temporal o no hay datos para ese periodo."}, 422
    except Exception as error:
        app.logger.warning("Gráfica temporal fallida (%s)", type(error).__name__)
        return {"error": "No se pudo obtener la serie temporal."}, 503
    finally:
        if connection is not None:
            connection.close()


def main():
    import argparse
    from .configuration import select_build
    from src.rag.llm import settings

    parser = argparse.ArgumentParser(description="Economic History AI · servidor Flask local")
    parser.add_argument('--build', default=os.getenv('RAG_BUILD') or None,
                        help="Reconstrucción independiente; usa RAG_BUILD o V1 si está vacío")
    parser.add_argument('--port', type=int, default=os.getenv('RAG_PORT', '8000'))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('El puerto debe estar entre 1 y 65535')
    config = settings()
    print('Generación y verificación:', config.provider, config.model, flush=True)
    if args.build:
        print('Comprobando la colección y cargando los modelos locales…', flush=True)
        select_build(args.build)
    print('Colección:', backend.rag.COLLECTION_NAME, flush=True)
    app.run(host='127.0.0.1', port=args.port, debug=False, use_reloader=False)


if __name__ == '__main__':
    main()
