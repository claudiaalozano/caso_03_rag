
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT / "databases"
    / "relational"
    / "economic_history.duckdb"
)

TABLES = [
    "un_national_accounts",
    "un_other_national_accounts"
]


def inspect_table(con, table):

    print("\n" + "=" * 70)
    print("TABLA:", table)
    print("=" * 70)

    # 1. Indicadores disponibles
    indicators = con.execute(f"""
        SELECT
            indicator,
            COUNT(*) AS observations
        FROM {table}
        GROUP BY indicator
        ORDER BY observations DESC, indicator
    """).fetchall()

    print("\nINDICADORES:", len(indicators))

    for name, count in indicators:
        print(f"  {name}: {count:,}")

    # 2. Unidades, archivos y años
    configurations = con.execute(f"""
        SELECT
            original_file,
            unit,
            MIN(year) AS first_year,
            MAX(year) AS last_year,
            COUNT(*) AS observations
        FROM {table}
        GROUP BY original_file, unit
        ORDER BY original_file, unit
    """).fetchall()

    print("\nCONFIGURACIONES DE ARCHIVOS:")

    for file, unit, start, end, count in configurations:
        print("\nArchivo:", file)
        print("  Unidad:", unit)
        print("  Periodo:", start, "-", end)
        print("  Registros:", count)

    # 3. PIB: indicadores con nombres relacionados
    gdp = con.execute(f"""
        SELECT DISTINCT indicator
        FROM {table}
        WHERE LOWER(indicator) LIKE '%gross domestic product%'
           OR LOWER(indicator) LIKE '%gdp%'
        ORDER BY indicator
    """).fetchall()

    print("\nINDICADORES RELACIONADOS CON PIB:")

    for row in gdp:
        print(" ", row[0])

    # 4. Ejemplos reales de España en 2020
    examples = con.execute(f"""
        SELECT
            country,
            indicator,
            year,
            value,
            unit,
            base_year,
            original_file
        FROM {table}
        WHERE country = 'Spain'
          AND year = 2020
          AND (
              LOWER(indicator) LIKE '%gross domestic product%'
              OR LOWER(indicator) LIKE '%gdp%'
          )
        ORDER BY indicator, original_file
        LIMIT 20
    """).fetchall()

    print("\nEJEMPLOS ESPANA 2020:")

    if not examples:
        print("No se encontraron registros con ese filtro.")

    for row in examples:
        print("\n", row)


def main():

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        for table in TABLES:
            inspect_table(con, table)


if __name__ == "__main__":
    main()
