
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "un"

files = sorted(RAW.glob("Download-*.xlsx"))

print("\nINSPECCION DE ARCHIVOS ECONOMICOS ONU")
print("=" * 70)

for file in files:
    print(f"\nARCHIVO: {file.name}")
    print("-" * 70)

    # Leer el título original
    title_df = pd.read_excel(
        file,
        header=None,
        nrows=1
    )

    title = str(title_df.iloc[0, 0])

    # Leer datos con encabezados en la tercera fila
    df = pd.read_excel(
        file,
        header=2
    )

    print("Titulo:", title)
    print("Filas:", len(df))
    print("Columnas:", len(df.columns))
    print("Primeras columnas:", df.columns[:6].tolist())

    # Identificar países y regiones
    if "Area/Country" in df.columns:
        print(
            "Paises y regiones:",
            df["Area/Country"].nunique()
        )

    # Identificar indicadores económicos
    if "IndicatorName" in df.columns:
        indicators = df["IndicatorName"].dropna().unique()
        print("Indicadores:", len(indicators))
        print("Ejemplos:", indicators[:5].tolist())

print("\nINSPECCION FINALIZADA")
