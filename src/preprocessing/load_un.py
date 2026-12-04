
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    ROOT / "data" / "processed"
    / "tabular" / "un"
    / "un_gdp_constant_usd.csv"
)

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

if not CSV_FILE.exists():
    raise FileNotFoundError(CSV_FILE)

if not DB_FILE.exists():
    raise FileNotFoundError(DB_FILE)

con = duckdb.connect(str(DB_FILE))

try:
    # Comprobar que existen las tablas anteriores
    wb_before = con.execute(
        "SELECT COUNT(*) FROM world_bank"
    ).fetchone()[0]

    imf_before = con.execute(
        "SELECT COUNT(*) FROM imf"
    ).fetchone()[0]

    # Crear tabla temporal para validar el CSV
    con.execute("""
        CREATE OR REPLACE TEMP TABLE un_staging AS
        SELECT
            TRY_CAST(area_id AS INTEGER) AS area_id,
            country,
            indicator,
            TRY_CAST(year AS INTEGER) AS year,
            TRY_CAST(value AS DOUBLE) AS value,
            unit,
            TRY_CAST(base_year AS INTEGER) AS base_year,
            source,
            dataset,
            original_file
        FROM read_csv_auto(
            ?,
            header = true,
            all_varchar = true
        )
    """, [str(CSV_FILE)])

    # Validaciones antes de cargar
    summary = con.execute("""
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (
                WHERE year IS NULL
                   OR value IS NULL
                   OR area_id IS NULL
                   OR base_year != 2020
                   OR unit != 'constant 2020 USD'
            ) AS invalid
        FROM un_staging
    """).fetchone()

    total, invalid = summary

    if total != 213396 or invalid != 0:
        raise ValueError(
            f"Validacion fallida: total={total}, invalidos={invalid}"
        )

    # Cargar en una transaccion
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("""
            CREATE OR REPLACE TABLE un_national_accounts AS
            SELECT * FROM un_staging
        """)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

    # Verificar que no se alteraron otras fuentes
    assert con.execute(
        "SELECT COUNT(*) FROM world_bank"
    ).fetchone()[0] == wb_before

    assert con.execute(
        "SELECT COUNT(*) FROM imf"
    ).fetchone()[0] == imf_before

    print("\nBASE DE DATOS ACTUALIZADA")
    print("=" * 50)

    tables = con.execute("""
        SELECT 'world_bank' AS tabla, COUNT(*) AS observaciones
        FROM world_bank

        UNION ALL

        SELECT 'imf', COUNT(*)
        FROM imf

        UNION ALL

        SELECT 'un_national_accounts', COUNT(*)
        FROM un_national_accounts
    """).fetchdf()

    print(tables.to_string(index=False))

    print("\nPIB MUNDIAL - NACIONES UNIDAS")

    world_gdp = con.execute("""
        SELECT year, value, unit
        FROM un_national_accounts
        WHERE country = 'World'
          AND indicator = 'Gross Domestic Product (GDP)'
          AND year BETWEEN 2020 AND 2024
        ORDER BY year
    """).fetchdf()

    print(world_gdp.to_string(index=False))

finally:
    con.close()
