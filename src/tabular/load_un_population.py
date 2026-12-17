
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "un"

DATA_FILE = (
    RAW / "WPP2024_Demographic_Indicators_Medium.csv.gz"
)

NOTES_FILE = (
    RAW / "WPP2024_Demographic_Indicators_notes.csv"
)

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

for file in [DATA_FILE, NOTES_FILE, DB_FILE]:
    if not file.exists():
        raise FileNotFoundError(file)

con = duckdb.connect(str(DB_FILE))

try:
    # 1. Cargar el archivo demografico comprimido.
    # Conservamos todas las columnas originales.
    con.execute("""
        CREATE OR REPLACE TEMP TABLE population_staging AS
        SELECT
            *,
            TRY_CAST(Time AS INTEGER) AS year,
            CASE
                WHEN TRY_CAST(Time AS INTEGER)
                     BETWEEN 1950 AND 2023
                    THEN 'estimate'
                WHEN TRY_CAST(Time AS INTEGER)
                     BETWEEN 2024 AND 2100
                    THEN 'projection'
                ELSE 'unknown'
            END AS data_status,
            'United Nations' AS source,
            'World Population Prospects 2024' AS dataset
        FROM read_csv_auto(
            ?,
            header = true,
            all_varchar = true
        )
    """, [str(DATA_FILE)])

    # 2. Cargar el diccionario de indicadores
    con.execute("""
        CREATE OR REPLACE TEMP TABLE notes_staging AS
        SELECT
            IndicatorNo AS indicator_number,
            Topic AS topic,
            Indicator AS indicator_code,
            IndicatorName AS indicator_name,
            Unit AS unit
        FROM read_csv_auto(
            ?,
            header = true,
            all_varchar = true
        )
    """, [str(NOTES_FILE)])

    # 3. Validar años y claves geograficas
    invalid = con.execute("""
        SELECT COUNT(*)
        FROM population_staging
        WHERE year IS NULL
           OR LocID IS NULL
           OR Location IS NULL
           OR Variant IS NULL
    """).fetchone()[0]

    if invalid:
        raise ValueError(
            f"Hay {invalid} registros sin claves validas"
        )

    # 4. Comprobar duplicados por lugar, año y variante
    duplicates = con.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT LocID, year, Variant, COUNT(*) AS n
            FROM population_staging
            GROUP BY LocID, year, Variant
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    if duplicates:
        raise ValueError(
            f"Hay {duplicates} combinaciones duplicadas"
        )

    # 5. Guardar ambas tablas en una transaccion
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("""
            CREATE OR REPLACE TABLE un_population AS
            SELECT * FROM population_staging
        """)

        con.execute("""
            CREATE OR REPLACE TABLE
                un_population_indicators AS
            SELECT * FROM notes_staging
        """)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    # 6. Resumen general
    print("\nPOBLACION ONU CARGADA")
    print("=" * 60)

    summary = con.execute("""
        SELECT
            COUNT(*) AS observaciones,
            COUNT(DISTINCT LocID) AS lugares,
            MIN(year) AS primer_anio,
            MAX(year) AS ultimo_anio
        FROM un_population
    """).fetchdf()

    print(summary.to_string(index=False))

    print("\nESTADO DE LOS DATOS")

    statuses = con.execute("""
        SELECT
            data_status,
            COUNT(*) AS observaciones
        FROM un_population
        GROUP BY data_status
        ORDER BY data_status
    """).fetchdf()

    print(statuses.to_string(index=False))

    print("\nDICCIONARIO DE INDICADORES")

    count = con.execute("""
        SELECT COUNT(*)
        FROM un_population_indicators
    """).fetchone()[0]

    print("Indicadores documentados:", count)

    # 7. Ejemplo: poblacion mundial
    print("\nPOBLACION MUNDIAL - EJEMPLO")

    world = con.execute("""
        SELECT
            year,
            TRY_CAST(TPopulation1July AS DOUBLE)
                AS population_thousands,
            data_status
        FROM un_population
        WHERE Location = 'World'
          AND Variant = 'Medium'
          AND year IN (1950, 2000, 2023, 2030, 2050)
        ORDER BY year
    """).fetchdf()

    print(world.to_string(index=False))

    print("\nBase de datos:", DB_FILE)

finally:
    con.close()
