
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "raw" / "un"
    / "Download-GDPconstant-USD-all.xlsx"
)

# Leer el principio del archivo sin interpretar encabezados
df = pd.read_excel(
    FILE,
    sheet_name=0,
    header=None,
    nrows=4
)

print("\nPRIMERAS FILAS DEL EXCEL")
print("=" * 60)

for i, row in df.iterrows():
    values = [
        str(v) for v in row.tolist()
        if pd.notna(v)
    ]
    print(f"Fila {i + 1}:", values[:12])

# Buscar referencias a unidades y precios constantes
wb = load_workbook(FILE, read_only=True, data_only=True)
ws = wb.worksheets[0]

print("\nTEXTOS SOBRE UNIDADES Y ANO BASE")
print("=" * 60)

keywords = (
    "2020", "constant", "price",
    "dollar", "unit", "base"
)

found = set()

for row in ws.iter_rows(min_row=1, max_row=8):
    for cell in row:
        value = cell.value

        if not isinstance(value, str):
            continue

        text = value.strip()

        if any(word in text.lower() for word in keywords):
            if text not in found:
                found.add(text)
                print(text[:400])

wb.close()
