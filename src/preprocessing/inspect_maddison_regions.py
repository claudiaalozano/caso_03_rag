
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "maddison"
    / "mpd2023_web.xlsx"
)

df = pd.read_excel(
    FILE,
    sheet_name="Regional data",
    header=None
)

print("\nDATOS REGIONALES DE MADDISON")
print("=" * 60)

print("Filas:", len(df))
print("Columnas:", len(df.columns))

print("\nPRIMERAS 3 FILAS:")
print(
    df.iloc[:3, :].to_string(
        index=False,
        header=False,
        max_cols=30
    )
)

print("\nENCABEZADOS POR COLUMNA:")
for i in range(len(df.columns)):
    print(
        f"Columna {i}:",
        f"fila 1={df.iloc[0, i]!r}",
        f"fila 2={df.iloc[1, i]!r}"
    )

# Identificar años a partir de la tercera fila
years = pd.to_numeric(
    df.iloc[2:, 0],
    errors="coerce"
)

print("\nPERIODO:")
print("Primer año:", years.min())
print("Último año:", years.max())
print("Años válidos:", years.notna().sum())

print("\nOBSERVACIONES POR COLUMNA:")
for i in range(1, len(df.columns)):
    values = pd.to_numeric(
        df.iloc[2:, i],
        errors="coerce"
    )
    print(
        f"Columna {i}:",
        values.notna().sum(),
        "valores"
    )
