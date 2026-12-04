
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "maddison"
    / "mpd2023_web.xlsx"
)

if not FILE.exists():
    raise FileNotFoundError(FILE)

excel = pd.ExcelFile(FILE)

print("\nHOJAS DE MADDISON")
print("=" * 60)

for sheet in excel.sheet_names:
    print("-", sheet)

# Inspeccionar las hojas con datos
for sheet in ["GDPpc", "Population", "Full data", "Regional data"]:
    print(f"\nHOJA: {sheet}")
    print("=" * 60)

    df = pd.read_excel(
        FILE,
        sheet_name=sheet,
        header=None,
        nrows=8
    )

    print("Primeras 8 filas y 10 columnas:")
    print(
        df.iloc[:, :10].to_string(
            index=False,
            header=False
        )
    )

print("\nINSPECCION FINALIZADA")
