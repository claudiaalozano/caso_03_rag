
from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "world_bank"
OUTPUT = ROOT / "data" / "metadata"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Archivos originales
data_file = next(RAW.glob("*_Data.csv"))
metadata_file = next(RAW.glob("*_Series - Metadata.csv"))

data = pd.read_csv(
    data_file,
    encoding="cp1252",
    dtype=str
).fillna("")

mixed = pd.read_csv(
    metadata_file,
    encoding="cp1252",
    dtype=str
).fillna("")

# Filas de documentación: código, licencia, nombre y definición.
metadata_rows = mixed[
    mixed.iloc[:, 1].eq("CC BY-4.0")
].copy()

# Comprobar que son las 9 definiciones esperadas.
if len(metadata_rows) != 9:
    raise ValueError(
        f"Esperábamos 9 definiciones y encontramos {len(metadata_rows)}"
    )

indicators = []

for _, row in metadata_rows.iterrows():
    indicators.append({
        "code": row.iloc[0],
        "license": row.iloc[1],
        "indicator_name": row.iloc[2],
        "definition": row.iloc[3],
        "source": "World Bank"
    })

# Comprobar que las otras 1958 filas coinciden
# con el CSV de datos, descontando el encabezado
# adicional de metadatos.
economic_rows = mixed[
    ~mixed.iloc[:, 1].eq("CC BY-4.0")
    & ~mixed.iloc[:, 0].eq("Code")
].reset_index(drop=True)

if not economic_rows.equals(data.reset_index(drop=True)):
    raise ValueError(
        "Las filas económicas no coinciden. Revisar antes de continuar."
    )

output = OUTPUT / "world_bank_indicators.json"

output.write_text(
    json.dumps(indicators, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("Datos económicos verificados:", len(economic_rows))
print("Definiciones extraídas:", len(indicators))
print("Archivo guardado:", output)
