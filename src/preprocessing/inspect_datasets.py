from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "data" / "metadata"

OUTPUT.mkdir(parents=True, exist_ok=True)

inventory = []

for file in RAW.rglob("*"):
    if not file.is_file():
        continue

    if file.suffix.lower() not in [".csv", ".xlsx", ".xls", ".gz"]:
        continue

    entry = {
        "source": file.parent.name,
        "filename": file.name,
        "path": file.relative_to(ROOT).as_posix()
    }

    try:
        if file.suffix.lower() in [".xlsx", ".xls"]:
            excel = pd.ExcelFile(file)
            entry["sheets"] = excel.sheet_names

        elif file.suffix.lower() in [".csv", ".gz"]:
            df = pd.read_csv(file, nrows=5, low_memory=False)
            entry["columns"] = df.columns.tolist()

        entry["status"] = "OK"

    except Exception as e:
        entry["status"] = "ERROR"
        entry["error"] = str(e)

    inventory.append(entry)

output = OUTPUT / "datasets_inventory.json"
output.write_text(
    json.dumps(inventory, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"Archivos identificados: {len(inventory)}")

for item in inventory:
    print(
        f"{item['source']} | "
        f"{item['filename']} | "
        f"{item['status']}"
    )