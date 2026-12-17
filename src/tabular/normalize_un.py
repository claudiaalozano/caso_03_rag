
from pathlib import Path
import pandas as pd
import re

ROOT = Path(__file__).resolve().parents[2]

RAW = (
    ROOT / "data" / "raw" / "un"
    / "Download-GDPconstant-USD-all.xlsx"
)

OUTPUT = (
    ROOT / "data" / "processed"
    / "tabular" / "un"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

# 1. Leer Excel (encabezados en la tercera fila)
df = pd.read_excel(
    RAW,
    sheet_name=0,
    header=2
)

# 2. Identificar columnas de años
year_columns = [
    col for col in df.columns
    if re.fullmatch(r"\d{4}", str(col))
]

print("Años detectados:", len(year_columns))

# 3. Transformar años de columnas a filas
long_df = df.melt(
    id_vars=[
        "Area/CountryID",
        "Area/Country",
        "IndicatorName"
    ],
    value_vars=year_columns,
    var_name="year",
    value_name="value_original"
)

# 4. Convertir años y valores
long_df["year"] = long_df["year"].astype(int)

long_df["value"] = pd.to_numeric(
    long_df["value_original"],
    errors="coerce"
)

# Eliminar únicamente observaciones sin valor
long_df = long_df.dropna(subset=["value"]).copy()

# 5. Normalizar nombres
long_df = long_df.rename(columns={
    "Area/CountryID": "area_id",
    "Area/Country": "country",
    "IndicatorName": "indicator"
})

# 6. Añadir metadatos de procedencia
long_df["source"] = "United Nations"
long_df["dataset"] = "National Accounts"
long_df["original_file"] = RAW.name

# Conservar el tipo de precio sin atribuir
# un año base hasta verificar los metadatos
long_df["unit"] = "constant USD"
long_df["base_year"] = pd.NA

# 7. Seleccionar columnas finales
long_df = long_df[[
    "area_id",
    "country",
    "indicator",
    "year",
    "value",
    "unit",
    "base_year",
    "source",
    "dataset",
    "original_file"
]]

# 8. Comprobar duplicados por clave
duplicates = long_df.duplicated(
    subset=["area_id", "indicator", "year"]
).sum()

if duplicates:
    raise ValueError(
        f"Se han encontrado {duplicates} observaciones duplicadas"
    )

# 9. Guardar CSV
output_file = OUTPUT / "un_gdp_constant_usd.csv"

long_df.to_csv(
    output_file,
    index=False,
    encoding="utf-8"
)

# 10. Mostrar resumen
print("\nNORMALIZACION ONU COMPLETADA")
print("=" * 50)

print("Observaciones:", len(long_df))
print("Paises y regiones:", long_df["area_id"].nunique())
print("Indicadores:", long_df["indicator"].nunique())
print(
    "Periodo:",
    long_df["year"].min(),
    "-",
    long_df["year"].max()
)

print("\nDATOS DEL PIB MUNDIAL:")

world_gdp = long_df[
    (long_df["country"] == "World")
    & (long_df["indicator"] == "Gross Domestic Product (GDP)")
]

print(
    world_gdp[["year", "value"]]
    .sort_values("year")
    .tail(5)
    .to_string(index=False)
)

print("\nArchivo generado:", output_file)
