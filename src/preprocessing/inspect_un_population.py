
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "un"

FILES = [
    "WPP2024_Demographic_Indicators_Medium.csv.gz",
    "WPP2024_Demographic_Indicators_notes.csv"
]

for filename in FILES:
    file = RAW / filename

    print(f"\nARCHIVO: {filename}")
    print("=" * 65)

    if not file.exists():
        print("NO ENCONTRADO:", file)
        continue

    # Leer una muestra sin cargar todo el archivo
    try:
        df = pd.read_csv(
            file,
            nrows=10,
            dtype=str,
            low_memory=False
        )
    except UnicodeDecodeError:
        df = pd.read_csv(
            file,
            nrows=10,
            dtype=str,
            encoding="cp1252"
        )

    print("Columnas:", len(df.columns))

    print("\nNOMBRES DE LAS COLUMNAS:")
    for col in df.columns:
        print("-", col)

    print("\nPRIMERAS 3 FILAS:")
    print(df.head(3).to_string(index=False))

    print("\nDIMENSIONES DE LA MUESTRA:", df.shape)

print("\nINSPECCION FINALIZADA")
