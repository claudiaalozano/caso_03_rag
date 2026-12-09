
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    ROOT / "data" / "processed"
    / "tabular" / "maddison"
    / "maddison_countries.csv"
)

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

EXPECTED_ROWS = 23280

if not CSV_FILE.exists():
    raise FileNotFoundError(CSV_FILE)

if not DB_FILE.exists():
    raise FileNotFoundError(DB_FILE)

con = duckdb.connect(str(DB_FILE))

try:
    # 1. Crear una tabla temporal con los datos
    con.execute("""
        CREATE OR REPLACE TEMP TABLE maddison_staging AS
        SELECT
            country_code,
            country,
            region,
            TRY_CAST(year AS INTEGER) AS year,
            TRY_CAST(gdp_per_capita AS DOUBLE) AS gdp_per_capita,
            gdp_per_capita_unit,
            TRY_CAST(gdp_base_year AS INTEGER) AS gdp_base_year,
            TRY_CAST(population AS DOUBLE) AS population,
            population_unit,
            source,
            dataset_version,
            original_file,
            original_sheet
        FROM read_csv_auto(
            ?,
            header = true,
            all_varchar = true
        )
    """, [str(CSV_FILE)])

    # 2. Validar los registros
    total, countries, invalid = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT country_code),
            COUNT(*) FILTER (
                WHERE country_code IS NULL
                   OR country IS NULL
                   OR year IS NULL
                   OR (gdp_per_capita IS NULL AND population IS NULL)
                   OR gdp_base_year != 2011
                   OR gdp_per_capita_unit IS NULL
                   OR population_unit IS NULL
                   OR source IS NULL
            )
        FROM maddison_staging
    """).fetchone()

    if total != EXPECTED_ROWS:
        raise ValueError(
            f"Esperadas {EXPECTED_ROWS} filas, encontradas {total}"
        )

    if countries != 169:
        raise ValueError(
            f"Esperados 169 paises, encontrados {countries}"
        )

    if invalid != 0:
        raise ValueError(
            f"Se encontraron {invalid} registros invalidos"
        )

    # 3. Comprobar duplicados
    duplicates = con.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT country_code, year
            FROM maddison_staging
            GROUP BY country_code, year
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    if duplicates:
        raise ValueError(
            f"Encontradas {duplicates} claves duplicadas"
        )

    # 4. Crear la tabla en una transaccion
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("""
            CREATE OR REPLACE TABLE maddison_countries AS
            SELECT * FROM maddison_staging
        """)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    # 5. Mostrar las tablas de la base de datos
    print("\nMADDISON CARGADO CORRECTAMENTE")
    print("=" * 60)

    tables = con.execute("""
        SELECT
            table_name
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """).fetchdf()

    print("\nTABLAS DISPONIBLES:")
    print(tables.to_string(index=False))

    print("\nDATOS DE MADDISON:")

    summary = con.execute("""
        SELECT
            COUNT(*) AS observaciones,
            COUNT(DISTINCT country_code) AS paises,
            MIN(year) AS primer_anio,
            MAX(year) AS ultimo_anio,
            COUNT(gdp_per_capita) AS datos_pib_pc,
            COUNT(population) AS datos_poblacion
        FROM maddison_countries
    """).fetchdf()

    print(summary.to_string(index=False))

    # 6. Primera consulta historica
    print("\nPIB PER CAPITA DE ESPANA:")

    spain = con.execute("""
        SELECT
            year,
            ROUND(gdp_per_capita, 2) AS gdp_per_capita,
            gdp_per_capita_unit
        FROM maddison_countries
        WHERE country_code = 'ESP'
          AND year IN (1900, 1950, 2000, 2020)
        ORDER BY year
    """).fetchdf()

    print(spain.to_string(index=False))

    print("\nBase de datos:", DB_FILE)

finally:
    con.close()
