
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "maddison"
    / "mpd2023_web.xlsx"
)

OUTPUT = (
    ROOT / "data" / "processed"
    / "tabular" / "maddison"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

# 1. Leer la hoja principal
df = pd.read_excel(
    FILE,
    sheet_name="Full data"
)

expected_columns = {
    "countrycode", "country", "region",
    "year", "gdppc", "pop"
}

if not expected_columns.issubset(df.columns):
    raise ValueError("Faltan columnas en Maddison")

# 2. Convertir tipos
df["year"] = pd.to_numeric(
    df["year"], errors="coerce"
)

df["gdppc"] = pd.to_numeric(
    df["gdppc"], errors="coerce"
)

df["pop"] = pd.to_numeric(
    df["pop"], errors="coerce"
)

# 3. Eliminar únicamente filas sin ningún dato
# económico ni demográfico
df = df.dropna(
    subset=["gdppc", "pop"],
    how="all"
).copy()

# 4. Validar años y códigos
if df["year"].isna().any():
    raise ValueError("Hay años no válidos")

if df["countrycode"].isna().any():
    raise ValueError("Hay países sin código")

df["year"] = df["year"].astype(int)

# 5. Conservar ambas variables, aunque
# solo una tenga datos para un año
df = df.rename(columns={
    "countrycode": "country_code",
    "gdppc": "gdp_per_capita",
    "pop": "population"
})

# 6. Añadir unidades y procedencia
df["gdp_per_capita_unit"] = (
    "2011 international dollars (PPP) per person"
)

df["population_unit"] = "thousand persons"

df["gdp_base_year"] = 2011

df["source"] = "Maddison Project Database"
df["dataset_version"] = "2023"
df["original_file"] = FILE.name
df["original_sheet"] = "Full data"

# 7. Comprobar duplicados
duplicates = df.duplicated(
    subset=["country_code", "year"]
).sum()

if duplicates:
    raise ValueError(
        f"Hay {duplicates} claves duplicadas"
    )

# 8. Guardar CSV
columns = [
    "country_code",
    "country",
    "region",
    "year",
    "gdp_per_capita",
    "gdp_per_capita_unit",
    "gdp_base_year",
    "population",
    "population_unit",
    "source",
    "dataset_version",
    "original_file",
    "original_sheet"
]

df = df[columns]

output_file = OUTPUT / "maddison_countries.csv"

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8"
)

# 9. Mostrar resultados
print("\nNORMALIZACION MADDISON COMPLETADA")
print("=" * 60)

print("Observaciones conservadas:", len(df))
print("Paises:", df["country_code"].nunique())
print("Periodo:", df["year"].min(), "-", df["year"].max())

print("\nCOBERTURA:")
print(
    "Con PIB per capita:",
    df["gdp_per_capita"].notna().sum()
)
print(
    "Con poblacion:",
    df["population"].notna().sum()
)
print(
    "Con ambos datos:",
    df[["gdp_per_capita", "population"]]
    .notna().all(axis=1).sum()
)

print("\nCOBERTURA DESDE 1900:")
modern = df[df["year"] >= 1900]
print("Observaciones:", len(modern))
print("Paises:", modern["country_code"].nunique())

print("\nArchivo generado:", output_file)