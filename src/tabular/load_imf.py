
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    ROOT / "data" / "processed" / "tabular"
    / "imf" / "imf_normalized.csv"
)

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

if not CSV_FILE.exists():
    raise FileNotFoundError(f"No existe el CSV: {CSV_FILE}")

if not DB_FILE.exists():
    raise FileNotFoundError(
        "No existe la base DuckDB. Ejecuta primero create_database.py"
    )

con = duckdb.connect(str(DB_FILE))

try:
    # Comprobar que la tabla anterior sigue existiendo
    world_bank_before = con.execute("""
        SELECT COUNT(*) FROM world_bank
    """).fetchone()[0]

    # Crear tabla temporal para validar la nueva carga
    con.execute("""
        CREATE OR REPLACE TEMP TABLE imf_staging AS
        SELECT
            country,
            series_code,
            indicator_code,
            indicator,
            TRY_CAST(year AS INTEGER) AS year,
            TRY_CAST(value AS DOUBLE) AS value,
            unit,
            scale,
            base_year,
            currency,
            publication_date,
            latest_actual_original,
            TRY_CAST(last_actual_year AS INTEGER) AS last_actual_year,
            data_status,
            projection_notes,
            source,
            dataset
        FROM read_csv_auto(
            ?,
            header = true,
            all_varchar = true
        )
    """, [str(CSV_FILE)])

    # Validaciones antes de modificar la base
    total = con.execute("""
        SELECT COUNT(*) FROM imf_staging
    """).fetchone()[0]

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM imf_staging
        WHERE year IS NULL
           OR value IS NULL
           OR series_code IS NULL
           OR data_status NOT IN (
               'actual', 'projection', 'unknown'
           )
    """).fetchone()[0]

    if total != 361508:
        raise ValueError(
            f"Esperábamos 361508 filas, encontramos {total}"
        )

    if invalid != 0:
        raise ValueError(
            f"Se encontraron {invalid} registros inválidos"
        )

    # Reemplazar solo la tabla IMF en una transacción
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("""
            CREATE OR REPLACE TABLE imf AS
            SELECT * FROM imf_staging
        """)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

    # Verificación de ambas tablas
    world_bank_after = con.execute("""
        SELECT COUNT(*) FROM world_bank
    """).fetchone()[0]

    if world_bank_before != world_bank_after:
        raise RuntimeError(
            "El número de registros del Banco Mundial ha cambiado"
        )

    print("\nBASE DE DATOS ACTUALIZADA")
    print("=" * 50)

    tables = con.execute("""
        SELECT
            'world_bank' AS tabla,
            COUNT(*) AS observaciones
        FROM world_bank

        UNION ALL

        SELECT
            'imf' AS tabla,
            COUNT(*) AS observaciones
        FROM imf
    """).fetchdf()

    print(tables.to_string(index=False))

    print("\nESTADO DE LOS DATOS DEL FMI")

    statuses = con.execute("""
        SELECT
            data_status,
            COUNT(*) AS observaciones
        FROM imf
        GROUP BY data_status
        ORDER BY observaciones DESC
    """).fetchdf()

    print(statuses.to_string(index=False))

    print("\nArchivo:", DB_FILE)

finally:
    con.close()
