"""Read-only, source-aware time-series queries and calculations.

Every series query names a dataset explicitly. This prevents accidental mixing
of currencies, price bases, concepts, or historical entity definitions.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Iterable

import duckdb

from src.consultas_economicas import DB_PATH, PAISES_ES

STAGING_DB_PATH = DB_PATH.parent / "economic_history_staging.duckdb"

@dataclass(frozen=True)
class SourceSpec:
    table: str
    entity_column: str
    indicator_column: str | None
    indicator_name_column: str | None
    value_column: str
    year_column: str
    unit_column: str | None
    source_column: str | None
    base_column: str | None = None
    status_column: str | None = None
    extra_filter: str = ""


SOURCE_SPECS = {
    "world_bank": SourceSpec("world_bank", "country", "indicator_code", "indicator", "value", "year", "unit", "source", "base_year"),
    "imf": SourceSpec("imf", "country", "indicator_code", "indicator", "value", "year", None, "source", "base_year", "data_status"),
    "un_national_accounts": SourceSpec("un_national_accounts", "country", "indicator", "indicator", "value", "year", "unit", "source", "base_year"),
    "un_other_national_accounts": SourceSpec("un_other_national_accounts", "country", "indicator", "indicator", "value", "year", "unit", "source", "base_year"),
    "world_bank_staging": SourceSpec("world_bank_expansion", "country", "indicator_code", "indicator", "value", "year", "unit", "source", None, "data_status"),
    "maddison_gdp_per_capita": SourceSpec("maddison_countries", "country", None, None, "gdp_per_capita", "year", "gdp_per_capita_unit", "source", "gdp_base_year", None, "gdp_per_capita IS NOT NULL"),
    "maddison_population": SourceSpec("maddison_countries", "country", None, None, "population", "year", "population_unit", "source", None, None, "population IS NOT NULL"),
}


def connect_readonly(path=DB_PATH):
    return duckdb.connect(str(path), read_only=True)


def connect_staging_readonly():
    """Connect to the isolated official-data staging DB, when it exists."""
    if not STAGING_DB_PATH.exists():
        raise FileNotFoundError(STAGING_DB_PATH)
    return connect_readonly(STAGING_DB_PATH)


def _column(expr: str | None, alias: str, default="NULL") -> str:
    return f'{expr} AS "{alias}"' if expr else f'{default} AS "{alias}"'


def _provenance_sql(source: str) -> str:
    expressions = {
        "world_bank": "concat_ws(' | ', NULLIF(definition,''), NULLIF(license,''))",
        "imf": "concat_ws(' | ', NULLIF(dataset,''), NULLIF(publication_date,''), NULLIF(projection_notes,''))",
        "un_national_accounts": "concat_ws(' | ', NULLIF(dataset,''), NULLIF(original_file,''))",
        "un_other_national_accounts": "concat_ws(' | ', NULLIF(dataset,''), NULLIF(original_file,''))",
        "world_bank_staging": "concat_ws(' | ', NULLIF(source_organization,''), NULLIF(source_note,''), NULLIF(source_url,''), NULLIF(last_updated,''))",
        "maddison_gdp_per_capita": "concat_ws(' | ', NULLIF(dataset_version,''), NULLIF(original_file,''), NULLIF(original_sheet,''))",
        "maddison_population": "concat_ws(' | ', NULLIF(dataset_version,''), NULLIF(original_file,''), NULLIF(original_sheet,''))",
    }
    return expressions[source]


def query_series(
    con: duckdb.DuckDBPyConnection,
    *,
    source: str,
    entity: str,
    indicator: str,
    start_year: int,
    end_year: int,
    unit: str | None = None,
    include_non_actual: bool = True,
    variant: str | None = None,
) -> dict[str, Any]:
    """Fetch one explicitly identified series and its provenance.

    `indicator` is a code for World Bank/IMF/Maddison and an exact indicator
    label for UN accounts. No fuzzy matching or unit conversion is performed.
    """
    if source != "un_population" and source not in SOURCE_SPECS:
        raise ValueError(f"Unsupported temporal source: {source}")
    if not isinstance(start_year, int) or not isinstance(end_year, int) or start_year > end_year:
        raise ValueError("Invalid year range")
    if source == "un_population":
        if not entity.startswith("LocID:"):
            raise ValueError("UN population entities must use the exact form 'LocID:<id>'")
        try:
            location_id = int(entity.partition(":")[2])
        except ValueError as exc:
            raise ValueError("UN population LocID must be an integer") from exc
        if not indicator.isidentifier():
            raise ValueError("Invalid UN population indicator column")
        available_columns = {row[0] for row in con.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='main' AND table_name='un_population'
        """).fetchall()}
        if indicator not in available_columns:
            raise ValueError(f"UN population indicator not found: {indicator}")
        unit_row = con.execute(
            "SELECT unit FROM un_population_indicators WHERE indicator_code = ?",
            [indicator],
        ).fetchone()
        if unit_row is None:
            raise ValueError(f"UN population indicator has no catalog metadata: {indicator}")
        selected_variant = variant or "Medium"
        predicates = ["p.LocID = ?", "p.year BETWEEN ? AND ?", "p.Variant = ?"]
        params: list[Any] = [location_id, start_year, end_year, selected_variant]
        if unit is not None:
            predicates.append("i.unit = ?")
            params.append(unit)
        if not include_non_actual:
            predicates.append("p.data_status = 'estimate'")
        sql = f'''SELECT p.year AS year, TRY_CAST(p."{indicator}" AS DOUBLE) AS value,
                         i.unit AS unit, p.source AS source,
                         p.dataset || '; variant=' || p.Variant AS base,
                         p.data_status AS data_status, i.indicator_name AS indicator_name,
                         p.dataset AS provenance, p.Location AS entity_name,
                         p.LocID AS entity_id, p.Variant AS selected_variant
                  FROM un_population p
                  JOIN un_population_indicators i ON i.indicator_code = ?
                  WHERE {' AND '.join(predicates)}
                  ORDER BY p.year'''
        rows = con.execute(sql, [indicator, *params]).fetchall()
        entity_label = entity
    else:
        spec = SOURCE_SPECS[source]
        predicates = [f'"{spec.entity_column}" = ?', f'"{spec.year_column}" BETWEEN ? AND ?']
        params = [entity, start_year, end_year]
        if source.startswith("maddison_"):
            if indicator not in ("gdp_per_capita", "population"):
                raise ValueError("Maddison indicator must be gdp_per_capita or population")
        elif spec.indicator_column:
            predicates.append(f'"{spec.indicator_column}" = ?')
            params.append(indicator)
        if source == "imf":
            unit_expr = "concat_ws(' | ', NULLIF(unit,''), NULLIF(scale,''), NULLIF(currency,''))"
        elif source == "un_other_national_accounts":
            unit_expr = "concat_ws(' | ', NULLIF(unit,''), NULLIF(currency,''), NULLIF(price_basis,''))"
        else:
            unit_expr = f'"{spec.unit_column}"' if spec.unit_column else "NULL"
        if unit is not None and spec.unit_column:
            predicates.append(f'"{spec.unit_column}" = ?')
            params.append(unit)
        elif unit is not None:
            predicates.append(f"{unit_expr} = ?")
            params.append(unit)
        if spec.extra_filter:
            predicates.append(spec.extra_filter)
        if spec.status_column and not include_non_actual and source != "world_bank_staging":
            predicates.append(f'"{spec.status_column}" = \'actual\'')

        value_sql = f'"{spec.value_column}"'
        sql = f'''SELECT "{spec.year_column}" AS year, {value_sql} AS value,
                         {unit_expr} AS unit,
                         {_column(spec.source_column, "source")},
                         {_column(spec.base_column, "base")},
                         {_column(spec.status_column, "data_status")},
                         {_column(spec.indicator_name_column, "indicator_name")},
                         {_provenance_sql(source)} AS provenance
                  FROM "{spec.table}" WHERE {' AND '.join(predicates)}
                  ORDER BY "{spec.year_column}"'''
        rows = con.execute(sql, params).fetchall()
        entity_label = entity
    names = [col[0] for col in con.description]
    observations = [dict(zip(names, row, strict=True)) for row in rows]
    entity_display = observations[0].get("entity_name", entity_label) if observations else entity_label
    if not observations:
        return {"source": source, "entity": entity_label, "entity_name": entity_label, "indicator": indicator,
                "start_year": start_year, "end_year": end_year, "observations": [],
                "missing_years": list(range(start_year, end_year + 1)), "unit": unit,
                "warnings": ["No observations found for the exact selection."],
                "variant": (variant or "Medium") if source == "un_population" else None}
    present = {int(row["year"]) for row in observations if row["value"] is not None}
    missing = [year for year in range(start_year, end_year + 1) if year not in present]
    units = {row["unit"] for row in observations if row["unit"] is not None}
    bases = {row["base"] for row in observations if row["base"] is not None}
    warnings = []
    years = [int(row["year"]) for row in observations]
    if len(years) != len(set(years)):
        warnings.append("More than one row per year matches this selection; add a unit or other series selector.")
    if len(units) > 1:
        warnings.append("Unit changes within the selected period; do not compare without review.")
    if len(bases) > 1:
        warnings.append("Price base changes within the selected period; do not compare without review.")
    if not units:
        warnings.append("The provider supplies no unit metadata for this selection; verify the definition before comparing values.")
    if source == "maddison_gdp_per_capita" and entity == "Former USSR" and end_year > 1991:
        warnings.append("Maddison labels this series 'Former USSR'; post-1991 values must not be described as USSR GDP.")
    def single_or_values(values):
        return next(iter(values)) if len(values) == 1 else sorted(values) if values else None

    return {"source": source, "entity": entity_label, "entity_name": entity_display, "indicator": indicator,
            "start_year": start_year, "end_year": end_year, "observations": observations,
            "missing_years": missing, "unit": single_or_values(units),
            "base": single_or_values(bases),
            "warnings": warnings, "variant": (variant or "Medium") if source == "un_population" else None}


def year_over_year(observations: Iterable[dict]) -> list[dict]:
    rows = list(observations)
    years = [int(row["year"]) for row in rows]
    if len(years) != len(set(years)):
        raise ValueError("Series has multiple values per year; select one exact unit/series first")
    by_year = {int(row["year"]): row.get("value") for row in rows}
    output = []
    for year in sorted(by_year):
        prev, cur = by_year.get(year - 1), by_year[year]
        if prev is None or cur is None:
            continue
        change_pct = None if prev == 0 else (cur / prev - 1) * 100
        output.append({"year": year, "previous_year": year - 1,
                       "value": cur, "previous_value": prev,
                       "absolute_change": cur - prev, "percent_change": change_pct})
    return output


def cumulative_change(observations: Iterable[dict]) -> dict[str, Any]:
    rows = list(observations)
    years = [int(row["year"]) for row in rows]
    if len(years) != len(set(years)):
        raise ValueError("Series has multiple values per year; select one exact unit/series first")
    valid = sorted((int(r["year"]), float(r["value"])) for r in rows if r.get("value") is not None)
    if len(valid) < 2:
        raise ValueError("At least two non-null observations are required")
    first_year, first = valid[0]
    last_year, last = valid[-1]
    return {"start_year": first_year, "end_year": last_year,
            "start_value": first, "end_value": last,
            "absolute_change": last - first,
            "percent_change": None if first == 0 else (last / first - 1) * 100}


def cagr(observations: Iterable[dict]) -> float:
    change = cumulative_change(observations)
    if change["start_value"] <= 0 or change["end_value"] < 0:
        raise ValueError("CAGR requires a positive start value and non-negative end value")
    years = change["end_year"] - change["start_year"]
    if years <= 0:
        raise ValueError("CAGR requires observations in different years")
    return ((change["end_value"] / change["start_value"]) ** (1 / years) - 1) * 100


def expansions_contractions(observations: Iterable[dict], *, values_are_growth_rates: bool = False) -> dict[str, list[int]]:
    """Classify expansion/contraction years without bridging data gaps.

    For GDP levels, adjacent-year level changes determine the sign. When the
    input itself is a growth-rate series, set `values_are_growth_rates=True`.
    """
    if values_are_growth_rates:
        rows = list(observations)
        years = [int(row["year"]) for row in rows]
        if len(years) != len(set(years)):
            raise ValueError("Series has multiple values per year; select one exact unit/series first")
        return {"expansion_years": [int(r["year"]) for r in rows if r.get("value") is not None and r["value"] > 0],
                "contraction_years": [int(r["year"]) for r in rows if r.get("value") is not None and r["value"] < 0],
                "unchanged_years": [int(r["year"]) for r in rows if r.get("value") == 0]}
    changes = year_over_year(observations)
    return {"expansion_years": [r["year"] for r in changes if r["absolute_change"] > 0],
            "contraction_years": [r["year"] for r in changes if r["absolute_change"] < 0],
            "unchanged_years": [r["year"] for r in changes if r["absolute_change"] == 0]}


def compare_periods(observations: Iterable[dict], event_year: int, before_years: int = 5, after_years: int = 5) -> dict[str, Any]:
    """Compare means before/after an event; descriptive, not causal."""
    if before_years < 1 or after_years < 1:
        raise ValueError("Period widths must be positive")
    valid = [(int(r["year"]), float(r["value"])) for r in observations if r.get("value") is not None]
    if len({year for year, _ in valid}) != len(valid):
        raise ValueError("Series has multiple values per year; select one exact unit/series first")
    before = [v for y, v in valid if event_year - before_years <= y < event_year]
    after = [v for y, v in valid if event_year <= y < event_year + after_years]
    if not before or not after:
        raise ValueError("Insufficient observations on both sides of event")
    mean_before, mean_after = sum(before) / len(before), sum(after) / len(after)
    return {"event_year": event_year, "before": {"years": before_years, "n": len(before), "mean": mean_before},
            "after": {"years": after_years, "n": len(after), "mean": mean_after},
            "absolute_difference": mean_after - mean_before,
            "percent_difference": None if mean_before == 0 else (mean_after / mean_before - 1) * 100,
            "interpretation": "Descriptive comparison only; does not establish causality."}


def summary_statistics(observations: Iterable[dict]) -> dict[str, float | int | None]:
    rows = list(observations)
    years = [int(row["year"]) for row in rows]
    if len(years) != len(set(years)):
        raise ValueError("Series has multiple values per year; select one exact unit/series first")
    values = [float(r["value"]) for r in rows if r.get("value") is not None]
    if not values:
        return {"n": 0, "mean": None, "median": None, "minimum": None, "maximum": None}
    ordered = sorted(values)
    n = len(ordered)
    median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
    return {"n": n, "mean": sum(values) / n, "median": median,
            "minimum": min(values), "maximum": max(values)}


def find_metadata_discontinuities(observations: Iterable[dict]) -> list[dict]:
    """Report years where source/unit/base/status metadata changes."""
    rows = sorted(observations, key=lambda row: row["year"])
    keys = ("source", "unit", "base", "data_status")
    changes = []
    for previous, current in zip(rows, rows[1:]):
        changed = {key: {"before": previous.get(key), "after": current.get(key)}
                   for key in keys if previous.get(key) != current.get(key)}
        if changed:
            changes.append({"year": current["year"], "metadata_changes": changed})
    return changes


def assert_comparable(series: Iterable[dict]) -> None:
    """Reject multi-series comparisons when unit/base differs."""
    items = list(series)
    if len(items) < 2:
        return
    if any(item.get("unit") is None for item in items):
        raise ValueError("At least one series has no unit metadata; comparison is unsafe until units are verified.")
    if any(isinstance(item.get(key), list) for item in items for key in ("unit", "base")):
        raise ValueError("A series changes unit or base inside the selected period; comparison is invalid.")
    signatures = {(item.get("unit"), item.get("base")) for item in items}
    if len(signatures) != 1:
        raise ValueError("Series have different units or price bases; comparison is invalid without conversion.")


def query_comparison(
    con: duckdb.DuckDBPyConnection,
    *,
    source: str,
    entities: Iterable[str],
    indicator: str,
    start_year: int,
    end_year: int,
    unit: str | None = None,
    include_non_actual: bool = True,
    variant: str | None = None,
) -> dict[str, Any]:
    """Query an exact series for several entities and require compatible units/bases."""
    entity_list = list(dict.fromkeys(entities))
    if len(entity_list) < 2:
        raise ValueError("At least two distinct entities are required")
    results = [query_series(con, source=source, entity=entity, indicator=indicator,
                            start_year=start_year, end_year=end_year, unit=unit,
                            include_non_actual=include_non_actual, variant=variant)
               for entity in entity_list]
    assert_comparable(results)
    return {"source": source, "indicator": indicator, "start_year": start_year,
            "end_year": end_year, "unit": results[0].get("unit"),
            "base": results[0].get("base"), "series": results}


def _normalize_question(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in value if not unicodedata.combining(char))


def _has_phrase(text: str, phrase: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


def classify_visualization_question(question: str) -> dict[str, Any] | None:
    """Recognize a bounded, data-only chart request; leave other questions to RAG."""
    text = _normalize_question(question)
    chart_intent = any(_has_phrase(text, phrase) for phrase in (
        "grafica", "grafico", "muestrame", "visualiza", "representa", "evolucion",
        "serie historica", "compara",
    ))
    if not chart_intent:
        return None
    years = list(dict.fromkeys(int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", text)))
    if len(years) not in (1, 2):
        raise ValueError("A chart requires one explicit year or a pair of boundary years")
    open_range = len(years) == 1 and any(_has_phrase(text, phrase) for phrase in (
        "desde", "a partir de", "despues de", "desde el", "from", "since", "after", "onwards",
    ))
    start_year, end_year = ((years[0], None) if open_range else
                            (years[0], years[0]) if len(years) == 1 else
                            (min(years), max(years)))
    if end_year is not None and end_year - start_year > 300:
        raise ValueError("Requested chart range is too wide")

    per_capita = any(_has_phrase(text, phrase) for phrase in ("per capita", "por habitante", "por persona"))
    ppp = any(_has_phrase(text, phrase) for phrase in ("ppa", "paridad de poder adquisitivo", "purchasing power parity"))
    real = any(_has_phrase(text, phrase) for phrase in ("real", "constante", "constant"))
    nominal = any(_has_phrase(text, phrase) for phrase in ("nominal", "corriente", "current"))
    if any(_has_phrase(text, phrase) for phrase in ("crecimiento del pib", "crecimiento pib", "variacion del pib", "gdp growth")):
        source, indicator = "world_bank", "NY.GDP.MKTP.KD.ZG"
    elif any(_has_phrase(text, phrase) for phrase in ("inflacion", "inflation")):
        source, indicator = "world_bank", "FP.CPI.TOTL.ZG"
    elif any(_has_phrase(text, phrase) for phrase in ("desempleo", "tasa de paro", "unemployment")):
        source, indicator = "world_bank", "SL.UEM.TOTL.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("poblacion", "population", "habitantes")):
        source, indicator = "un_population", "TPopulation1July"
    elif any(_has_phrase(text, phrase) for phrase in ("reservas", "reservas internacionales", "international reserves")):
        source, indicator = "world_bank_staging", "FI.RES.TOTL.CD"
    elif any(_has_phrase(text, phrase) for phrase in ("deuda externa", "external debt")):
        source, indicator = "world_bank_staging", "DT.DOD.DECT.CD"
    elif any(_has_phrase(text, phrase) for phrase in ("gasto militar", "military expenditure")):
        source, indicator = "world_bank_staging", "MS.MIL.XPND.GD.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("inversion extranjera directa", "foreign direct investment", "ied")):
        source, indicator = "world_bank_staging", "BX.KLT.DINV.WD.GD.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("gini", "desigualdad", "inequality")):
        source, indicator = "world_bank_staging", "SI.POV.GINI"
    elif any(_has_phrase(text, phrase) for phrase in ("pobreza", "poverty")):
        source, indicator = "world_bank_staging", "SI.POV.NAHC"
    elif any(_has_phrase(text, phrase) for phrase in ("empleo en agricultura", "employment in agriculture")):
        source, indicator = "world_bank_staging", "SL.AGR.EMPL.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("empleo en industria", "employment in industry")):
        source, indicator = "world_bank_staging", "SL.IND.EMPL.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("empleo en servicios", "employment in services")):
        source, indicator = "world_bank_staging", "SL.SRV.EMPL.ZS"
    elif any(_has_phrase(text, phrase) for phrase in ("tipo de interes", "interest rate", "tipo de interés")):
        source, indicator = "world_bank_staging", "FR.INR.RINR"
    elif any(_has_phrase(text, phrase) for phrase in ("tipo de cambio", "exchange rate")):
        source, indicator = "world_bank_staging", "PA.NUS.FCRF"
    elif any(_has_phrase(text, phrase) for phrase in ("pib", "producto interior bruto", "gdp")):
        source = "world_bank_staging" if per_capita and (ppp or not real and not nominal) else "world_bank"
        if ppp:
            indicator = "NY.GDP.PCAP.PP.KD" if per_capita and real else "NY.GDP.PCAP.PP.CD" if per_capita else "NY.GDP.MKTP.PP.CD"
            source = "world_bank_staging"
        elif per_capita:
            indicator = "NY.GDP.PCAP.KD" if real else "NY.GDP.PCAP.CD"
            source = "world_bank" if indicator == "NY.GDP.PCAP.KD" else "world_bank_staging"
        else:
            indicator = "NY.GDP.MKTP.CD" if nominal else "NY.GDP.MKTP.KD"
            source = "world_bank"
    else:
        raise ValueError("No supported indicator was identified in the chart request")
    chart_type = "bar" if start_year == end_year or "barras" in text or "bar chart" in text else "line"
    return {"source": source, "indicator": indicator, "start_year": start_year,
            "end_year": end_year, "chart_type": chart_type, "question": question}


def latest_available_year(
    con: duckdb.DuckDBPyConnection,
    *,
    source: str,
    entity: str,
    indicator: str,
    unit: str | None = None,
    variant: str | None = None,
) -> int:
    """Return the latest non-null observation for one exact stored series."""
    if source == "un_population":
        if not entity.startswith("LocID:"):
            raise ValueError("UN population entities must use a LocID")
        location_id = int(entity.partition(":")[2])
        column = indicator
        available = {row[0] for row in con.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema='main' AND table_name='un_population'"
        ).fetchall()}
        if column not in available or not column.isidentifier():
            raise ValueError("Unknown population indicator")
        predicates = ["LocID = ?", "Variant = ?", f'TRY_CAST("{column}" AS DOUBLE) IS NOT NULL']
        params: list[Any] = [location_id, variant or "Medium"]
        if unit is not None:
            predicates.append("EXISTS (SELECT 1 FROM un_population_indicators i WHERE i.indicator_code = ? AND i.unit = ?)")
            params.extend([indicator, unit])
        value = con.execute(
            f'SELECT MAX(year) FROM un_population WHERE {" AND ".join(predicates)}', params
        ).fetchone()[0]
    else:
        if source not in SOURCE_SPECS:
            raise ValueError("Unsupported temporal source")
        spec = SOURCE_SPECS[source]
        predicates = [f'"{spec.entity_column}" = ?']
        params = [entity]
        if source.startswith("maddison_"):
            if indicator not in ("gdp_per_capita", "population"):
                raise ValueError("Unsupported Maddison indicator")
        elif spec.indicator_column:
            predicates.append(f'"{spec.indicator_column}" = ?')
            params.append(indicator)
        if unit is not None and spec.unit_column:
            predicates.append(f'"{spec.unit_column}" = ?')
            params.append(unit)
        if spec.extra_filter:
            predicates.append(spec.extra_filter)
        if spec.status_column and source != "world_bank_staging":
            predicates.append(f'"{spec.status_column}" = \'actual\'')
        value_expr = f'TRY_CAST("{spec.value_column}" AS DOUBLE)'
        predicates.append(f"{value_expr} IS NOT NULL")
        value = con.execute(
            f'SELECT MAX("{spec.year_column}") FROM "{spec.table}" WHERE {" AND ".join(predicates)}', params
        ).fetchone()[0]
    if value is None:
        raise ValueError("No observed years are available for this series")
    return int(value)


def resolve_visualization_entities(question: str, con: duckdb.DuckDBPyConnection, source: str) -> list[dict[str, str]]:
    """Resolve country names or common Spanish demonyms against stored entity IDs."""
    text = _normalize_question(question)
    if source == "un_population":
        rows = con.execute("""
            SELECT DISTINCT CAST(LocID AS VARCHAR) id, Location name, ISO3_code code
            FROM un_population WHERE Variant='Medium' AND ISO3_code IS NOT NULL
        """).fetchall()
    else:
        table = "world_bank_expansion" if source == "world_bank_staging" else "world_bank"
        rows = con.execute(f"SELECT DISTINCT country_code, country FROM {table} WHERE country_code IS NOT NULL AND country IS NOT NULL").fetchall()
    by_code: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        if source == "un_population":
            entity_id, name, code = row
            entity = {"entity": f"LocID:{entity_id}", "entity_name": name, "code": code}
        else:
            code, name = row
            entity = {"entity": name, "entity_name": name, "code": code}
        by_code.setdefault(str(code).upper(), []).append(entity)

    aliases = {**PAISES_ES}
    aliases.update({
        "espanol": "ESP", "espanola": "ESP", "aleman": "DEU", "alemana": "DEU",
        "frances": "FRA", "francesa": "FRA", "italiano": "ITA", "italiana": "ITA",
        "britanico": "GBR", "britanica": "GBR", "estadounidense": "USA",
        "japones": "JPN", "japonesa": "JPN", "chino": "CHN", "china": "CHN",
    })
    found: dict[str, dict[str, str]] = {}
    for alias, code in aliases.items():
        if _has_phrase(text, _normalize_question(alias)):
            for entity in by_code.get(str(code).upper(), []):
                found[entity["entity"]] = entity
    for entities in by_code.values():
        for entity in entities:
            if _has_phrase(text, _normalize_question(entity["entity_name"])):
                found[entity["entity"]] = entity
    if not found:
        raise ValueError("No country or area name matched the available series")
    if len(found) > 5:
        raise ValueError("Chart comparison is limited to five entities")
    return list(found.values())

