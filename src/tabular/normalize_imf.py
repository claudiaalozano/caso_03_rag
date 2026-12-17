
from pathlib import Path
import pandas as pd
import re

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "imf"
OUTPUT = ROOT / "data" / "processed" / "tabular" / "imf"
OUTPUT.mkdir(parents=True, exist_ok=True)

file = next(RAW.glob("dataset_*IMF.RES_WEO*.csv"))

df = pd.read_csv(
    file,
    dtype=str,
    low_memory=False
)

# 1. Detectar columnas de años
year_columns = [
    col for col in df.columns
    if re.fullmatch(r"\d{4}", col)
]

# 2. Extraer el código económico
# Ejemplo: SYR.NGDP_RPCH.A -> NGDP_RPCH
df["indicator_code"] = df["SERIES_CODE"].str.extract(
    r"^[^.]+\.(.+)\.[^.]+$"
)

# 3. Conservar los metadatos importantes
metadata_columns = [
    "COUNTRY",
    "SERIES_CODE",
    "indicator_code",
    "INDICATOR",
    "UNIT",
    "SCALE",
    "BASE_YEAR",
    "PRIMARY_DOMESTIC_CURRENCY",
    "PUBLICATION_DATE",
    "LATEST_ACTUAL_ANNUAL_DATA",
    "BASIS_OF_PROJECTIONS"
]

# 4. Transformar años de columnas a filas
long_df = df.melt(
    id_vars=metadata_columns,
    value_vars=year_columns,
    var_name="year",
    value_name="value_original"
)

long_df["year"] = long_df["year"].astype(int)

# 5. Convertir valores a números
long_df["value"] = pd.to_numeric(
    long_df["value_original"],
    errors="coerce"
)

# Eliminar únicamente observaciones sin valor numérico
long_df = long_df.dropna(subset=["value"]).copy()

# 6. Identificar el último año efectivo
# Solo usamos metadatos con un año calendario inequívoco.
last_actual = long_df[
    "LATEST_ACTUAL_ANNUAL_DATA"
].str.fullmatch(r"\d{4}", na=False)

long_df["last_actual_year"] = pd.to_numeric(
    long_df["LATEST_ACTUAL_ANNUAL_DATA"].where(last_actual),
    errors="coerce"
)

# 7. Clasificar los períodos
long_df["data_status"] = "unknown"

actual = (
    long_df["last_actual_year"].notna()
    & (long_df["year"] <= long_df["last_actual_year"])
)

projection = (
    long_df["last_actual_year"].notna()
    & (long_df["year"] > long_df["last_actual_year"])
)

long_df.loc[actual, "data_status"] = "actual"
long_df.loc[projection, "data_status"] = "projection"

# 8. Normalizar nombres de columnas
long_df = long_df.rename(columns={
    "COUNTRY": "country",
    "SERIES_CODE": "series_code",
    "INDICATOR": "indicator",
    "UNIT": "unit",
    "SCALE": "scale",
    "BASE_YEAR": "base_year",
    "PRIMARY_DOMESTIC_CURRENCY": "currency",
    "PUBLICATION_DATE": "publication_date",
    "LATEST_ACTUAL_ANNUAL_DATA": "latest_actual_original",
    "BASIS_OF_PROJECTIONS": "projection_notes"
})

long_df["source"] = "IMF"
long_df["dataset"] = "World Economic Outlook"

# 9. Seleccionar las columnas finales
long_df = long_df[[
    "country",
    "series_code",
    "indicator_code",
    "indicator",
    "year",
    "value",
    "unit",
    "scale",
    "base_year",
    "currency",
    "publication_date",
    "latest_actual_original",
    "last_actual_year",
    "data_status",
    "projection_notes",
    "source",
    "dataset"
]]

# 10. Guardar CSV normalizado
output_file = OUTPUT / "imf_normalized.csv"

long_df.to_csv(
    output_file,
    index=False,
    encoding="utf-8"
)

print("\nNORMALIZACION FMI COMPLETADA")
print("=" * 50)
print("Observaciones:", len(long_df))
print("Economias:", long_df["country"].nunique())
print("Indicadores:", long_df["indicator_code"].nunique())
print("Periodo:", long_df["year"].min(), "-",
      long_df["year"].max())

print("\nESTADO DE LOS DATOS")
print(long_df["data_status"].value_counts())

print("\nArchivo generado:", output_file)
