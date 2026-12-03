
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"

files = [
    RAW / "imf" / "WEOhistorical.xlsx",
    RAW / "maddison" / "mpd2023_web.xlsx",
    RAW / "un" / "Download-GDPconstant-USD-all.xlsx",
]

for file in files:
    print(f"\n{'=' * 60}")
    print("ARCHIVO:", file.name)

    excel = pd.ExcelFile(file)

    for sheet in excel.sheet_names[:3]:
        print(f"\nHOJA: {sheet}")

        df = pd.read_excel(
            file,
            sheet_name=sheet,
            header=None,
            nrows=6
        )

        print(df.iloc[:, :8].to_string(index=False, header=False))


print(f"\n{'=' * 60}")
print("BANCO MUNDIAL")

for file in (RAW / "world_bank").glob("*.csv"):
    print("\nARCHIVO:", file.name)

    df = pd.read_csv(
        file,
        nrows=3,
        low_memory=False
    )

    print(df.iloc[:, :8].to_string(index=False))
