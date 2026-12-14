
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "databases" / "relational" / "economic_history.duckdb"

if not DB_PATH.exists():
    raise FileNotFoundError(f"No existe la base de datos: {DB_PATH}")

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    tables = con.execute("""
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_type = 'BASE TABLE'
          AND table_schema NOT IN ('information_schema', 'pg_catalog')
        ORDER BY table_schema, table_name
    """).fetchall()

    print("\nTABLAS DISPONIBLES:")
    for schema, table in tables:
        print(f"- {schema}.{table}")

    print("\nCOLUMNAS DE WORLD_BANK:")
    columns = con.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = 'world_bank'
        ORDER BY ordinal_position
    """).fetchall()

    for name, dtype in columns:
        print(f"{name}: {dtype}")

    print("\nEJEMPLOS DE WORLD_BANK:")
    rows = con.execute("""
        SELECT *
        FROM world_bank
        LIMIT 3
    """).fetchdf()

    print(rows.to_string(index=False))

finally:
    con.close()
