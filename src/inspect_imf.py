
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT / "databases"
    / "relational"
    / "economic_history.duckdb"
)

con = duckdb.connect(str(DB_PATH), read_only=True)

try:

    # -------------------------------------------
    # 1. CATALOGO DE INDICADORES
    # -------------------------------------------

    print("\n" + "=" * 70)
    print("CATALOGO DE INDICADORES DEL FMI")
    print("=" * 70)

    indicadores = con.execute("""
        SELECT
            indicator_code,
            MIN(indicator) AS descripcion,
            STRING_AGG(DISTINCT COALESCE(unit, 'NULL'), ', ')
                AS unidades,
            STRING_AGG(DISTINCT COALESCE(scale, 'NULL'), ', ')
                AS escalas,
            COUNT(*) AS registros
        FROM imf
        GROUP BY indicator_code
        ORDER BY indicator_code
    """).fetchall()

    print("Total indicadores:", len(indicadores))

    for code, description, units, scales, total in indicadores:

        print(f"\nCodigo: {code}")
        print(f"Descripcion: {description}")
        print(f"Unidad: {units}")
        print(f"Escala: {scales}")
        print(f"Registros: {total}")

    # -------------------------------------------
    # 2. INDICADORES ECONOMICOS PRINCIPALES
    # -------------------------------------------

    print("\n" + "=" * 70)
    print("INDICADORES DE INTERES PARA NUESTRO RAG")
    print("=" * 70)

    principales = con.execute("""
        SELECT DISTINCT
            indicator_code,
            indicator,
            unit,
            scale
        FROM imf
        WHERE
            LOWER(indicator) LIKE '%gross domestic product%'
            OR LOWER(indicator) LIKE '%inflation%'
            OR LOWER(indicator) LIKE '%unemployment%'
            OR LOWER(indicator) LIKE '%consumer price%'
        ORDER BY indicator_code
    """).fetchall()

    for code, description, unit, scale in principales:

        print(f"\n{code}: {description}")
        print(f"  Unidad: {unit}")
        print(f"  Escala: {scale}")

    # -------------------------------------------
    # 3. ESTADO DE LOS DATOS
    # -------------------------------------------

    print("\n" + "=" * 70)
    print("ESTADO DE LOS DATOS DEL FMI")
    print("=" * 70)

    estados = con.execute("""
        SELECT
            data_status,
            COUNT(*) AS total,
            MIN(year) AS primer_ano,
            MAX(year) AS ultimo_ano
        FROM imf
        GROUP BY data_status
        ORDER BY data_status
    """).fetchall()

    for status, total, start, end in estados:
        print(
            f"{status}: {total:,} registros "
            f"({start}-{end})"
        )

    # -------------------------------------------
    # 4. EJEMPLO: ESPANA 2023 Y 2027
    # -------------------------------------------

    print("\n" + "=" * 70)
    print("EJEMPLO: ESPANA, 2023 Y 2027")
    print("=" * 70)

    ejemplo = con.execute("""
        SELECT
            country,
            indicator_code,
            indicator,
            year,
            value,
            unit,
            scale,
            data_status,
            publication_date
        FROM imf
        WHERE country = 'Spain'
          AND year IN (2023, 2027)
          AND indicator_code IN (
              'NGDPD',
              'NGDP_RPCH',
              'PCPIPCH',
              'LUR'
          )
        ORDER BY indicator_code, year
    """).fetchall()

    for row in ejemplo:
        print("\n", row)

finally:
    con.close()
