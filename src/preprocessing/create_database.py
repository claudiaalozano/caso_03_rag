
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = (
    ROOT / "data" / "processed" / "tabular"
    / "world_bank" / "world_bank_final.csv"
)

DB_FILE = ROOT / "databases" / "relational" / "economic_history.duckdb"

DB_FILE.parent.mkdir(parents=True, exist_ok=True)

# Comprobar que tenemos los datos preparados
if not CSV_FILE.exists():
    raise FileNotFoundError(f"No existe: {CSV_FILE}")

# Leer el CSV normalizado
df = pd.read_csv(CSV_FILE)

# Conectarnos a DuckDB
con = duckdb.connect(str(DB_FILE))

try:
    # Crear la tabla con nuestros datos
    con.register("world_bank_csv", df)

    con.execute("""
        CREATE OR REPLACE TABLE world_bank AS
        SELECT
            country,
            country_code,
            indicator,
            indicator_code,
            CAST(year AS INTEGER) AS year,
            CAST(value AS DOUBLE) AS value,
            source,
            definition,
            license,
            unit,
            CAST(base_year AS INTEGER) AS base_year
        FROM world_bank_csv
    """)

    # Comprobar los registros
    total = con.execute("""
        SELECT COUNT(*)
        FROM world_bank
    """).fetchone()[0]

    print("BASE DE DATOS CREADA")
    print("Archivo:", DB_FILE)
    print("Observaciones cargadas:", total)

    
    # Comprobar la cobertura mundial
    resumen = con.execute("""
        SELECT
            COUNT(*) AS observaciones,
            COUNT(DISTINCT country_code) AS paises_territorios,
            COUNT(DISTINCT indicator_code) AS indicadores,
            MIN(year) AS primer_anio,
            MAX(year) AS ultimo_anio
        FROM world_bank
    """).fetchdf()

    print("\nCOBERTURA DE LA BASE DE DATOS")
    print(resumen.to_string(index=False))

    # Comprobar datos de diferentes países
    ejemplos = con.execute("""
        SELECT
            country,
            year,
            value,
            unit
        FROM world_bank
        WHERE country_code IN ('ESP', 'USA', 'CHN', 'DEU', 'JPN')
          AND indicator_code = 'NY.GDP.MKTP.CD'
          AND year = 2020
        ORDER BY country
    """).fetchdf()

    print("\nEJEMPLOS DE PIB NOMINAL EN 2020")
    print(ejemplos.to_string(index=False))


finally:
    con.close()
