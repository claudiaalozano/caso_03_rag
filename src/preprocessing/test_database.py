
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

DB_FILE = (
    ROOT / "databases" / "relational"
    / "economic_history.duckdb"
)

con = duckdb.connect(str(DB_FILE), read_only=True)

try:
    resumen = con.execute("""
        SELECT
            COUNT(*) AS observaciones,
            COUNT(DISTINCT country_code) AS paises_territorios,
            COUNT(DISTINCT indicator_code) AS indicadores,
            MIN(year) AS primer_anio,
            MAX(year) AS ultimo_anio
        FROM world_bank
    """).fetchdf()

    print("\nCOBERTURA DE NUESTRA BASE DE DATOS")
    print(resumen.to_string(index=False))

    ejemplos = con.execute("""
        SELECT
            country,
            country_code,
            year,
            value,
            unit
        FROM world_bank
        WHERE country_code IN (
            'ESP', 'USA', 'CHN',
            'BRA', 'ZAF', 'IND',
            'JPN', 'AUS'
        )
        AND indicator_code = 'NY.GDP.MKTP.CD'
        AND year = 2020
        ORDER BY country
    """).fetchdf()

    print("\nPIB NOMINAL EN 2020 - DIFERENTES PAISES")
    print(ejemplos.to_string(index=False))

finally:
    con.close()
