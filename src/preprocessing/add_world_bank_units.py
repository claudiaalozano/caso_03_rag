
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed" / "tabular"
    / "world_bank" / "world_bank_normalized.csv"
)

df = pd.read_csv(FILE)

# Código original del indicador:
# unidad, año base (si corresponde)
UNITS = {
    "NY.GDP.MKTP.CD": ("current USD", None),
    "NY.GDP.MKTP.KD": ("constant 2015 USD", 2015),
    "NY.GDP.MKTP.KD.ZG": ("annual %", None),
    "NY.GDP.PCAP.KD": ("constant 2015 USD per person", 2015),
    "FP.CPI.TOTL.ZG": ("annual %", None),
    "SL.UEM.TOTL.ZS": ("% of labor force", None),
    "GC.DOD.TOTL.GD.ZS": ("% of GDP", None),
    "NE.EXP.GNFS.ZS": ("% of GDP", None),
    "NE.IMP.GNFS.ZS": ("% of GDP", None)
}

# Validar que conocemos todos los indicadores
unknown = set(df["indicator_code"]) - set(UNITS)

if unknown:
    raise ValueError(f"Indicadores sin unidad: {unknown}")

df["unit"] = df["indicator_code"].map(
    lambda code: UNITS[code][0]
)

df["base_year"] = df["indicator_code"].map(
    lambda code: UNITS[code][1]
)

# Guardar en un archivo nuevo sin sobrescribir
output = FILE.parent / "world_bank_final.csv"

df.to_csv(
    output,
    index=False,
    encoding="utf-8"
)

print("ARCHIVO FINAL GENERADO")
print("Observaciones:", len(df))
print("Indicadores:", df["indicator_code"].nunique())
print("Unidades pendientes:", df["unit"].isna().sum())
print("Archivo:", output)
