
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

con = duckdb.connect(str(DB_FILE))

try:
    con.execute("BEGIN TRANSACTION")

    try:
        # Clasificar el año 2101 como proyección
        con.execute("""
            UPDATE un_population
            SET data_status = 'projection'
            WHERE year = 2101
              AND data_status = 'unknown'
        """)

        # Comprobar que no quedan datos sin clasificar
        unknown = con.execute("""
            SELECT COUNT(*)
            FROM un_population
            WHERE data_status = 'unknown'
        """).fetchone()[0]

        if unknown != 0:
            raise ValueError(
                f"Quedan {unknown} registros sin clasificar"
            )

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    print("\nCLASIFICACION CORREGIDA")
    print("=" * 50)

    result = con.execute("""
        SELECT
            data_status,
            COUNT(*) AS observaciones
        FROM un_population
        GROUP BY data_status
        ORDER BY data_status
    """).fetchdf()

    print(result.to_string(index=False))

    print("\nTOTAL DE OBSERVACIONES:")

    total = con.execute("""
        SELECT COUNT(*)
        FROM un_population
    """).fetchone()[0]

    print(total)

finally:
    con.close()
