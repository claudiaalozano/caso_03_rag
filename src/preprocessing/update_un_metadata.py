
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed"
    / "tabular" / "un"
    / "un_gdp_constant_usd.csv"
)

df = pd.read_csv(FILE)

# Actualizar las unidades y el año base
df["unit"] = "constant 2020 USD"
df["base_year"] = 2020

# Comprobar la información
print("\nVALIDACION DE METADATOS")
print("=" * 50)

print("Observaciones:", len(df))
print("Unidades:", df["unit"].unique())
print("Ano base:", df["base_year"].unique())
print("Fuente:", df["source"].unique())

if len(df) != 213396:
    raise ValueError("El numero de registros ha cambiado")

# Guardar sin modificar el Excel original
df.to_csv(FILE, index=False, encoding="utf-8")

print("\nMETADATOS ACTUALIZADOS CORRECTAMENTE")
print("Archivo:", FILE)
