
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "un"
    / "Download-GDPconstant-USD-all.xlsx"
)

# La tercera fila contiene los encabezados
df = pd.read_excel(
    FILE,
    sheet_name=0,
    header=2
)

print("\nDATOS DE NACIONES UNIDAS")
print("=" * 50)

print("Filas:", len(df))
print("Columnas:", len(df.columns))

print("\nPRIMERAS COLUMNAS:")
print(df.columns[:12].tolist())

print("\nPRIMERAS FILAS:")
print(df.iloc[:8, :8].to_string(index=False))

print("\nINDICADORES DISPONIBLES:")
print(df["IndicatorName"].dropna().unique())

print("\nPAISES Y REGIONES:")
print(df["Area/Country"].nunique())
