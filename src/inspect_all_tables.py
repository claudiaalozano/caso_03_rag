
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT / "databases"
    / "relational"
    / "economic_history.duckdb"
)

TABLES = [
    "imf",
    "un_national_accounts",
    "un_other_national_accounts",
    "un_population",
    "maddison_countries"
]

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    for table in TABLES:

        print("\n" + "=" * 70)
        print(f"TABLA: {table}")
        print("=" * 70)

        # Numero de registros
        total = con.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]

        print(f"\nTotal registros: {total:,}")

        # Estructura de columnas
        columns = con.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'main'
              AND table_name = ?
            ORDER BY ordinal_position
            """,
            [table]
        ).fetchall()

        print("\nCOLUMNAS:")

        for column, dtype in columns:
            print(f"  {column}: {dtype}")

        # Ejemplo de dos registros
        print("\nEJEMPLOS:")

        df = con.execute(
            f'SELECT * FROM "{table}" LIMIT 2'
        ).fetchdf()

        print(df.to_string(index=False, max_colwidth=35))

finally:
    con.close()
