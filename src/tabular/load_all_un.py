
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    ROOT / "data" / "processed"
    / "tabular" / "un"
    / "un_other_datasets.csv"
)

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

EXPECTED_ROWS = 827560
EXPECTED_FILES = 7

if not CSV_FILE.exists():
    raise FileNotFoundError(CSV_FILE)

if not DB_FILE.exists():
    raise FileNotFoundError(DB_FILE)

con = duckdb.connect(str(DB_FILE))

try:
    # Comprobar las tablas que ya tenemos
    previous = {}

    for table in [
        "world_bank",
        "imf",
        "un_national_accounts"
    ]:
        previous[table] = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

    # Crear tabla temporal para validar el CSV
    con.execute("""
        CREATE OR REPLACE TEMP TABLE un_staging AS
        SELECT
            TRY_CAST(country_id AS INTEGER) AS country_id,
            country,
            currency,
            indicator,
            TRY_CAST(year AS INTEGER) AS year,
            TRY_CAST(value AS DOUBLE) AS value,
            unit,
            price_basis,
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

    # Validaciones
    total, files_count, invalid = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT original_file),
            COUNT(*) FILTER (
                WHERE country_id IS NULL
                   OR country IS NULL
                   OR indicator IS NULL
                   OR year IS NULL
                   OR value IS NULL
                   OR NOT isfinite(value)
                   OR unit IS NULL
                   OR price_basis IS NULL
                   OR original_file IS NULL
            )
        FROM un_staging
    """).fetchone()

    if total != EXPECTED_ROWS:
        raise ValueError(
            f"Esperadas {EXPECTED_ROWS} filas, encontradas {total}"
        )

    if files_count != EXPECTED_FILES:
        raise ValueError(
            f"Esperados {EXPECTED_FILES} archivos, encontrados {files_count}"
        )

    if invalid != 0:
        raise ValueError(
            f"Encontrados {invalid} registros invalidos"
        )

    duplicates = con.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT
                original_file,
                country_id,
                indicator,
                year,
                COUNT(*) AS n
            FROM un_staging
            GROUP BY
                original_file,
                country_id,
                indicator,
                year
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    if duplicates:
        raise ValueError(
            f"Encontradas {duplicates} claves duplicadas"
        )

    # Cargar de forma segura
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("""
            CREATE OR REPLACE TABLE
                un_other_national_accounts AS
            SELECT *
            FROM un_staging
        """)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    # Verificar que no se modificaron las tablas antiguas
    for table, expected in previous.items():
        current = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        if current != expected:
            raise RuntimeError(
                f"Ha cambiado la tabla {table}"
            )

    print("\nBASE DE DATOS ACTUALIZADA")
    print("=" * 60)

    result = con.execute("""
        SELECT
            'world_bank' AS tabla,
            COUNT(*) AS observaciones
        FROM world_bank

        UNION ALL

        SELECT 'imf', COUNT(*)
        FROM imf

        UNION ALL

        SELECT 'un_national_accounts', COUNT(*)
        FROM un_national_accounts

        UNION ALL

        SELECT 'un_other_national_accounts', COUNT(*)
        FROM un_other_national_accounts
    """).fetchdf()

    print(result.to_string(index=False))

    print("\nOBSERVACIONES POR ARCHIVO ONU")
    print("=" * 60)

    details = con.execute("""
        SELECT
            original_file,
            COUNT(*) AS observaciones
        FROM un_other_national_accounts
        GROUP BY original_file
        ORDER BY original_file
    """).fetchdf()

    print(details.to_string(index=False))

    print("\nTOTAL DE REGISTROS EN DUCKDB:")
    print(result["observaciones"].sum())

    print("\nArchivo:", DB_FILE)

finally:
    con.close()
