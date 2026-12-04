
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "maddison"
    / "mpd2023_web.xlsx"
)

# 1. Leer la tabla principal
df = pd.read_excel(
    FILE,
    sheet_name="Full data"
)

print("\nDATOS PRINCIPALES DE MADDISON")
print("=" * 60)

print("Filas:", len(df))
print("Columnas:", df.columns.tolist())
print("Paises:", df["countrycode"].nunique())

print(
    "Periodo:",
    df["year"].min(),
    "-",
    df["year"].max()
)

print("\nVALORES DISPONIBLES")
print("PIB per capita:", df["gdppc"].notna().sum())
print("Poblacion:", df["pop"].notna().sum())

print("\nDATOS DESDE 1900")
modern = df[df["year"] >= 1900]

print("Filas:", len(modern))
print("PIB per capita:", modern["gdppc"].notna().sum())
print("Poblacion:", modern["pop"].notna().sum())

# 2. Consultar algunas observaciones
print("\nEJEMPLOS HISTORICOS")
print("=" * 60)

examples = df[
    df["countrycode"].isin(["ESP", "USA", "CHN"])
    & df["year"].isin([1900, 1950, 2000, 2020])
]

print(
    examples[
        ["country", "year", "gdppc", "pop"]
    ].sort_values(["country", "year"])
    .to_string(index=False)
)

# 3. Buscar referencias metodologicas
for sheet in ["Notes", "Sources"]:
    print(f"\nHOJA: {sheet}")
    print("=" * 60)

    notes = pd.read_excel(
        FILE,
        sheet_name=sheet,
        header=None,
        nrows=15
    )

    for _, row in notes.iterrows():
        values = [
            str(value)[:300]
            for value in row
            if pd.notna(value)
        ]

        if values:
            print(" | ".join(values[:4]))
