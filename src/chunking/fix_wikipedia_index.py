
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]

INDEX_FILE = (
    ROOT / "data" / "metadata"
    / "wikipedia_index.json"
)

BACKUP_FILE = INDEX_FILE.with_name(
    "wikipedia_index_backup.json"
)

with INDEX_FILE.open("r", encoding="utf-8") as f:
    index = json.load(f)

# Crear copia de seguridad
if not BACKUP_FILE.exists():
    shutil.copy2(INDEX_FILE, BACKUP_FILE)

# Agrupar registros por identificador real del artículo
unique = {}
discarded = []

for key, record in index.items():
    page_id = str(record["page_id"])
    path = ROOT / record["file"]

    if page_id not in unique:
        unique[page_id] = (key, record)
        continue

    previous_key, previous_record = unique[page_id]
    previous_path = ROOT / previous_record["file"]

    # Preferir el registro cuyo archivo existe
    if path.exists() and not previous_path.exists():
        discarded.append(previous_key)
        unique[page_id] = (key, record)
    else:
        discarded.append(key)

clean_index = {
    key: record
    for key, record in unique.values()
}

# Verificar todos los archivos antes de guardar
missing = [
    record["file"]
    for record in clean_index.values()
    if not (ROOT / record["file"]).exists()
]

if missing:
    raise ValueError(
        f"Quedan archivos sin localizar: {missing}"
    )

with INDEX_FILE.open("w", encoding="utf-8") as f:
    json.dump(
        clean_index,
        f,
        ensure_ascii=False,
        indent=2
    )

print("\nINDICE DE WIKIPEDIA CORREGIDO")
print("=" * 60)
print("Entradas originales:", len(index))
print("Articulos unicos:", len(clean_index))
print("Entradas duplicadas retiradas:", len(discarded))
print("Archivos faltantes:", len(missing))
print("Copia de seguridad:", BACKUP_FILE)

print("\nENTRADAS RETIRADAS:")
for key in discarded:
    print("-", key)
