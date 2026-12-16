"""Read-only inventory of economic time-series coverage in DuckDB.

Run from the repository root with:
    .venv/Scripts/python.exe src/preprocessing/audit_duckdb_coverage.py

Outputs a long coverage matrix and a compact summary under
data/processed/audit/. The database is opened read_only=True.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "databases/relational/economic_history.duckdb"
OUT = ROOT / "data/processed/audit"
MATRIX = OUT / "series_coverage.csv"
SUMMARY = OUT / "summary.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quoted(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def fetch_dicts(con, sql: str) -> list[dict]:
    result = con.execute(sql)
    names = [item[0] for item in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def matrix_rows(con) -> list[dict]:
    outputs = []
    statements = [
        ("world_bank", """
            SELECT country_code entity_code, country entity, indicator_code,
                   indicator, unit, CAST(base_year AS VARCHAR) base_year,
                   source, definition methodology, license,
                   MIN(year) FILTER (WHERE value IS NOT NULL) year_min,
                   MAX(year) FILTER (WHERE value IS NOT NULL) year_max,
                   COUNT(DISTINCT year) FILTER (WHERE value IS NOT NULL) years_observed,
                   COUNT(*) FILTER (WHERE value IS NOT NULL) observations,
                   NULL::BIGINT gaps_inside, NULL::BIGINT actual_observations,
                   NULL::BIGINT projection_observations, NULL::BIGINT unknown_status_observations,
                   NULL::INTEGER actual_year_max, NULL::INTEGER projection_year_min
            FROM world_bank
            GROUP BY ALL
        """),
        ("imf", """
            SELECT country entity, series_code entity_code, indicator_code,
                   indicator, COALESCE(unit, 'Unknown') || COALESCE(' | ' || scale, '') ||
                       COALESCE(' | ' || currency, '') unit,
                   COALESCE(base_year, currency) base_year, source, dataset methodology,
                   NULL::VARCHAR license,
                   MIN(year) FILTER (WHERE value IS NOT NULL) year_min,
                   MAX(year) FILTER (WHERE value IS NOT NULL) year_max,
                   COUNT(DISTINCT year) FILTER (WHERE value IS NOT NULL) years_observed,
                   COUNT(*) FILTER (WHERE value IS NOT NULL) observations,
                   NULL::BIGINT gaps_inside,
                   COUNT(*) FILTER (WHERE data_status='actual') actual_observations,
                   COUNT(*) FILTER (WHERE data_status='projection') projection_observations,
                   COUNT(*) FILTER (WHERE data_status='unknown') unknown_status_observations,
                   MAX(year) FILTER (WHERE data_status='actual') actual_year_max,
                   MIN(year) FILTER (WHERE data_status='projection') projection_year_min
            FROM imf
            GROUP BY ALL
        """),
        ("un_national_accounts", """
            SELECT country entity, CAST(area_id AS VARCHAR) entity_code, NULL::VARCHAR indicator_code,
                   indicator, unit, CAST(base_year AS VARCHAR) base_year,
                   source, dataset || ' | ' || original_file methodology, NULL::VARCHAR license,
                   MIN(year) FILTER (WHERE value IS NOT NULL) year_min,
                   MAX(year) FILTER (WHERE value IS NOT NULL) year_max,
                   COUNT(DISTINCT year) FILTER (WHERE value IS NOT NULL) years_observed,
                   COUNT(*) FILTER (WHERE value IS NOT NULL) observations,
                   NULL::BIGINT gaps_inside, NULL::BIGINT actual_observations,
                   NULL::BIGINT projection_observations, NULL::BIGINT unknown_status_observations,
                   NULL::INTEGER actual_year_max, NULL::INTEGER projection_year_min
            FROM un_national_accounts
            GROUP BY ALL
        """),
        ("un_other_national_accounts", """
            SELECT country entity, CAST(country_id AS VARCHAR) entity_code, NULL::VARCHAR indicator_code,
                   indicator, unit || COALESCE(' | ' || currency,'') ||
                       COALESCE(' | ' || price_basis,'') unit,
                   CAST(base_year AS VARCHAR) base_year,
                   source, dataset || ' | ' || original_file methodology, NULL::VARCHAR license,
                   MIN(year) FILTER (WHERE value IS NOT NULL) year_min,
                   MAX(year) FILTER (WHERE value IS NOT NULL) year_max,
                   COUNT(DISTINCT year) FILTER (WHERE value IS NOT NULL) years_observed,
                   COUNT(*) FILTER (WHERE value IS NOT NULL) observations,
                   NULL::BIGINT gaps_inside, NULL::BIGINT actual_observations,
                   NULL::BIGINT projection_observations, NULL::BIGINT unknown_status_observations,
                   NULL::INTEGER actual_year_max, NULL::INTEGER projection_year_min
            FROM un_other_national_accounts
            GROUP BY ALL
        """),
    ]
    for source, sql in statements:
        for row in fetch_dicts(con, sql):
            row["source_table"] = source
            if row.get("year_min") is not None and row.get("year_max") is not None:
                row["gaps_inside"] = max(
                    0, int(row["year_max"]) - int(row["year_min"]) + 1
                    - int(row["years_observed"] or 0)
                )
            outputs.append(row)

    # UN World Population Prospects is a wide table; unpivot its 59 documented
    # series in SQL while retaining LocID to distinguish duplicated labels.
    population_columns = {
        row[0] for row in con.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='main' AND table_name='un_population'
        """).fetchall()
    }
    indicators = fetch_dicts(con, """
        SELECT indicator_code, indicator_name, unit
        FROM un_population_indicators
        ORDER BY TRY_CAST(indicator_number AS INTEGER)
    """)
    indicators = [row for row in indicators if row["indicator_code"] in population_columns]
    names = [row["indicator_code"] for row in indicators]
    in_list = ", ".join(quoted(name) for name in names)
    pop_sql = f"""
        SELECT CAST(p.LocID AS VARCHAR) || COALESCE(' / ' || p.ISO3_code, '') entity_code,
               p.Location entity, NULL::VARCHAR indicator_code,
               i.indicator_name indicator, i.unit, NULL::VARCHAR base_year,
               p.source, p.dataset || '; variant=' || p.Variant || '; type=' || p.LocTypeName methodology,
               NULL::VARCHAR license,
               MIN(p.year) FILTER (WHERE TRY_CAST(p.value AS DOUBLE) IS NOT NULL) year_min,
               MAX(p.year) FILTER (WHERE TRY_CAST(p.value AS DOUBLE) IS NOT NULL) year_max,
               COUNT(DISTINCT p.year) FILTER (WHERE TRY_CAST(p.value AS DOUBLE) IS NOT NULL) years_observed,
               COUNT(*) FILTER (WHERE TRY_CAST(p.value AS DOUBLE) IS NOT NULL) observations,
               NULL::BIGINT gaps_inside,
               COUNT(*) FILTER (WHERE p.data_status='estimate' AND TRY_CAST(p.value AS DOUBLE) IS NOT NULL) actual_observations,
               COUNT(*) FILTER (WHERE p.data_status='projection' AND TRY_CAST(p.value AS DOUBLE) IS NOT NULL) projection_observations,
               0::BIGINT unknown_status_observations,
               MAX(p.year) FILTER (WHERE p.data_status='estimate' AND TRY_CAST(p.value AS DOUBLE) IS NOT NULL) actual_year_max,
               MIN(p.year) FILTER (WHERE p.data_status='projection' AND TRY_CAST(p.value AS DOUBLE) IS NOT NULL) projection_year_min,
               'un_population' source_table
        FROM un_population UNPIVOT (value FOR measure IN ({in_list})) p
        JOIN un_population_indicators i ON i.indicator_code=p.measure
        GROUP BY p.LocID,p.Location,p.ISO3_code,i.indicator_name,i.unit,p.source,p.dataset,p.Variant,p.LocTypeName
        HAVING COUNT(*) FILTER (WHERE TRY_CAST(p.value AS DOUBLE) IS NOT NULL) > 0
    """
    for row in fetch_dicts(con, pop_sql):
        if row.get("year_min") is not None and row.get("year_max") is not None:
            row["gaps_inside"] = max(
                0, int(row["year_max"]) - int(row["year_min"]) + 1
                - int(row["years_observed"] or 0)
            )
        outputs.append(row)

    # Maddison stores two measures per country/year in one row.
    maddison_sql = """
        SELECT country_code entity_code, country entity, NULL::VARCHAR indicator_code,
               'GDP per capita' indicator, gdp_per_capita_unit unit,
               CAST(gdp_base_year AS VARCHAR) base_year, source,
               dataset_version || ' | ' || original_file || ' | ' || original_sheet methodology,
               NULL::VARCHAR license,
               MIN(year) FILTER (WHERE gdp_per_capita IS NOT NULL) year_min,
               MAX(year) FILTER (WHERE gdp_per_capita IS NOT NULL) year_max,
               COUNT(DISTINCT year) FILTER (WHERE gdp_per_capita IS NOT NULL) years_observed,
               COUNT(gdp_per_capita) observations,
               NULL::BIGINT gaps_inside, NULL::BIGINT actual_observations,
               NULL::BIGINT projection_observations, NULL::BIGINT unknown_status_observations,
               NULL::INTEGER actual_year_max, NULL::INTEGER projection_year_min,
               'maddison_countries' source_table
        FROM maddison_countries WHERE year BETWEEN 1900 AND 2099 GROUP BY ALL
        UNION ALL
        SELECT country_code, country, NULL::VARCHAR,
               'Population', population_unit, CAST(gdp_base_year AS VARCHAR), source,
               dataset_version || ' | ' || original_file || ' | ' || original_sheet,
               NULL::VARCHAR license,
               MIN(year) FILTER (WHERE population IS NOT NULL),
               MAX(year) FILTER (WHERE population IS NOT NULL),
               COUNT(DISTINCT year) FILTER (WHERE population IS NOT NULL),
               COUNT(population), NULL::BIGINT, NULL::BIGINT, NULL::BIGINT, NULL::BIGINT,
               NULL::INTEGER, NULL::INTEGER, 'maddison_countries'
        FROM maddison_countries WHERE year BETWEEN 1900 AND 2099 GROUP BY ALL
    """
    for row in fetch_dicts(con, maddison_sql):
        if row.get("year_min") is not None and row.get("year_max") is not None:
            row["gaps_inside"] = max(
                0, int(row["year_max"]) - int(row["year_min"]) + 1
                - int(row["years_observed"] or 0)
            )
        outputs.append(row)
    return outputs


def summarize(con) -> dict:
    tables = fetch_dicts(con, """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema='main' AND table_type='BASE TABLE' ORDER BY table_name
    """)
    row_counts = {}
    for item in tables:
        name = item["table_name"]
        row_counts[name] = con.execute(f"SELECT COUNT(*) FROM {quoted(name)}").fetchone()[0]
    return {
        "database": DB.relative_to(ROOT).as_posix(),
        "database_sha256": sha256(DB),
        "tables": row_counts,
        "world_bank": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT country_code) entities,
                   COUNT(DISTINCT indicator_code) indicators, MIN(year) year_min, MAX(year) year_max,
                   COUNT(*) FILTER (WHERE value IS NULL) missing_values,
                   COUNT(*) FILTER (WHERE value IS NOT NULL) populated_values,
                   COUNT(DISTINCT country_code || '|' || indicator_code || '|' || year) key_count
            FROM world_bank
        """)[0],
        "imf": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT country) entities,
                   COUNT(DISTINCT indicator) indicators, COUNT(DISTINCT series_code) series,
                   MIN(year) year_min, MAX(year) year_max,
                   COUNT(*) FILTER (WHERE data_status='actual') actual,
                   COUNT(*) FILTER (WHERE data_status='projection') projections,
                   COUNT(*) FILTER (WHERE data_status='unknown') status_unknown,
                   MIN(publication_date) publication_date_min, MAX(publication_date) publication_date_max,
                   MIN(last_actual_year) latest_actual_field_min, MAX(last_actual_year) latest_actual_field_max,
                   COUNT(*) FILTER (WHERE last_actual_year IS NOT NULL) rows_with_last_actual
            FROM imf
        """)[0],
        "un_national_accounts": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT country) entities,
                   COUNT(DISTINCT indicator) indicators, MIN(year) year_min, MAX(year) year_max,
                   COUNT(*) FILTER (WHERE value IS NULL) missing_values,
                   COUNT(DISTINCT unit) units, COUNT(DISTINCT base_year) base_years
            FROM un_national_accounts
        """)[0],
        "un_other_national_accounts": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT country) entities,
                   COUNT(DISTINCT indicator) indicators, MIN(year) year_min, MAX(year) year_max,
                   COUNT(*) FILTER (WHERE value IS NULL) missing_values,
                   COUNT(DISTINCT unit) units, COUNT(DISTINCT price_basis) price_bases,
                   COUNT(DISTINCT original_file) original_files
            FROM un_other_national_accounts
        """)[0],
        "un_population": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT LocID) entities,
                   MIN(year) year_min, MAX(year) year_max, COUNT(DISTINCT data_status) statuses,
                   COUNT(*) FILTER (WHERE data_status='estimate') estimates,
                   COUNT(*) FILTER (WHERE data_status='projection') projections
            FROM un_population
        """)[0],
        "un_population_indicators": fetch_dicts(con, """
            SELECT COUNT(*) indicators, COUNT(DISTINCT topic) topics FROM un_population_indicators
        """)[0],
        "un_population_indicator_columns": fetch_dicts(con, """
            SELECT COUNT(*) catalog_indicators,
                   COUNT(*) FILTER (WHERE c.column_name IS NOT NULL) loaded_columns,
                   COUNT(*) FILTER (WHERE c.column_name IS NULL) catalog_only
            FROM un_population_indicators i
            LEFT JOIN information_schema.columns c
              ON c.table_schema='main' AND c.table_name='un_population'
             AND c.column_name=i.indicator_code
        """)[0],
        "maddison_countries": fetch_dicts(con, """
            SELECT COUNT(*) observations, COUNT(DISTINCT country_code) entities,
                   MIN(year) year_min, MAX(year) year_max,
                   COUNT(gdp_per_capita) gdp_pc_values, COUNT(population) population_values,
                   COUNT(*) FILTER (WHERE gdp_per_capita IS NULL) gdp_pc_missing,
                   COUNT(*) FILTER (WHERE population IS NULL) population_missing,
                   MIN(gdp_base_year) base_year, MIN(dataset_version) dataset_version
            FROM maddison_countries
        """)[0],
        "integrity": {
            "world_bank_duplicate_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT country_code,indicator_code,year FROM world_bank
                GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
            "imf_duplicate_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT country,series_code,year FROM imf
                GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
            "un_national_accounts_duplicate_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT area_id,indicator,year,unit,base_year
                FROM un_national_accounts GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
            "un_other_accounts_duplicate_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT country_id,indicator,year,unit,price_basis,
                base_year,currency,original_file FROM un_other_national_accounts
                GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
            "un_population_duplicate_full_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT LocID,ISO3_code,Location,Variant,year,data_status,
                dataset,source FROM un_population GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
            "maddison_duplicate_keys": con.execute("""
                SELECT COUNT(*) FROM (SELECT country_code,year FROM maddison_countries
                GROUP BY ALL HAVING COUNT(*)>1)
            """).fetchone()[0],
        },
        "historical_entities": {
            "maddison": fetch_dicts(con, """
                SELECT country_code,country,MIN(year) year_min,MAX(year) year_max,
                       COUNT(*) rows,COUNT(gdp_per_capita) gdp_pc_values,COUNT(population) population_values
                FROM maddison_countries WHERE country_code IN ('SUN','YUG','CSK','DEU')
                GROUP BY ALL ORDER BY country_code
            """),
            "un": fetch_dicts(con, """
                SELECT DISTINCT country FROM (
                    SELECT country FROM un_national_accounts
                    UNION ALL SELECT country FROM un_other_national_accounts
                ) WHERE lower(country) LIKE '%soviet%' OR lower(country) LIKE '%ussr%' OR lower(country) LIKE '%yugoslav%'
                    OR lower(country) LIKE '%czechoslovak%' OR lower(country) LIKE '%german%'
                ORDER BY country
            """),
            "imf": fetch_dicts(con, """
                SELECT DISTINCT country FROM imf WHERE lower(country) LIKE '%soviet%'
                    OR lower(country) LIKE '%yugoslav%' OR lower(country) LIKE '%czechoslovak%'
                    OR lower(country) LIKE '%german%' ORDER BY country
            """),
        },
    }


def main() -> None:
    if not DB.exists():
        raise FileNotFoundError(DB)
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    try:
        summary = summarize(con)
        rows = matrix_rows(con)
    finally:
        con.close()
    columns = [
        "source_table", "entity", "entity_code", "indicator_code", "indicator", "unit",
        "base_year", "source", "methodology", "license", "year_min", "year_max",
        "years_observed", "observations", "gaps_inside", "actual_observations",
        "projection_observations", "unknown_status_observations", "actual_year_max",
        "projection_year_min",
    ]
    with MATRIX.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    summary["coverage_matrix"] = MATRIX.relative_to(ROOT).as_posix()
    summary["coverage_matrix_rows"] = len(rows)
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "read_only": True, "matrix_rows": len(rows), "matrix": str(MATRIX),
        "summary": str(SUMMARY), "tables": summary["tables"],
        "coverage": {key: summary[key] for key in (
            "world_bank", "imf", "un_national_accounts", "un_other_national_accounts",
            "un_population", "un_population_indicators", "maddison_countries"
        )},
        "integrity": summary["integrity"],
        "historical_entities": summary["historical_entities"],
        "database_sha256": summary["database_sha256"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
