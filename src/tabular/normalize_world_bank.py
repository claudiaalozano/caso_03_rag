
from pathlib import Path
import pandas as pd
import re
import json

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "world_bank"
OUTPUT = ROOT / "data" / "processed" / "tabular" / "world_bank"
METADATA = ROOT / "data" / "metadata"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Leer el archivo original
file = next(RAW.glob("*_Data.csv"))

df = pd.read_csv(
    file,
    encoding="cp1252",
    dtype=str,
    low_memory=False
)

# Localizar columnas correspondientes a años
year_columns = [
    col for col in df.columns
    if re.fullmatch(r"\d{4} \[YR\d{4}\]", col)
]

# Pasar los años de columnas a filas
long_df = df.melt(
    id_vars=[
        "Country Name",
        "Country Code",
        "Series Name",
        "Series Code"
    ],
    value_vars=year_columns,
    var_name="year_original",
    value_name="value_original"
)

# Extraer el año
long_df["year"] = (
    long_df["year_original"]
    .str.extract(r"(\d{4})")
    .astype(int)
)

# Convertir datos numéricos
long_df["value"] = pd.to_numeric(
    long_df["value_original"].replace("..", pd.NA),
    errors="coerce"
)

# Eliminar observaciones sin dato
long_df = long_df.dropna(subset=["value"])

# Normalizar los nombres de las columnas
long_df = long_df.rename(columns={
    "Country Name": "country",
    "Country Code": "country_code",
    "Series Name": "indicator",
    "Series Code": "indicator_code"
})

# Conservar información de la fuente
long_df["source"] = "World Bank"

# Leer las definiciones de los indicadores
metadata_file = METADATA / "world_bank_indicators.json"

indicators = json.loads(
    metadata_file.read_text(encoding="utf-8")
)

definitions = {
    item["code"]: item for item in indicators
}

long_df["definition"] = long_df["indicator_code"].map(
    lambda code: definitions.get(code, {}).get("definition")
)

long_df["license"] = long_df["indicator_code"].map(
    lambda code: definitions.get(code, {}).get("license")
)

# Conservar columnas útiles
long_df = long_df[[
    "country",
    "country_code",
    "indicator",
    "indicator_code",
    "year",
    "value",
    "source",
    "definition",
    "license"
]]

# Guardar CSV normalizado
output_file = OUTPUT / "world_bank_normalized.csv"

long_df.to_csv(
    output_file,
    index=False,
    encoding="utf-8"
)

print("NORMALIZACION COMPLETADA")
print("Observaciones validas:", len(long_df))
print("Paises o territorios:", long_df["country_code"].nunique())
print("Indicadores:", long_df["indicator_code"].nunique())
print("Periodo:", long_df["year"].min(), "-", long_df["year"].max())
print("Archivo guardado:", output_file)
