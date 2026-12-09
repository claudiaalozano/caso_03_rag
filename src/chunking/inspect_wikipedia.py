
from pathlib import Path
from collections import Counter
import json

ROOT = Path(__file__).resolve().parents[2]

WIKI_DIR = ROOT / "data" / "raw" / "wikipedia"
INDEX_FILE = ROOT / "data" / "metadata" / "wikipedia_index.json"

if not WIKI_DIR.exists():
    raise FileNotFoundError(WIKI_DIR)

files = sorted(WIKI_DIR.rglob("*.txt"))

print("\nINSPECCION DE WIKIPEDIA")
print("=" * 60)

print("Articulos TXT encontrados:", len(files))

categories = Counter()
empty_files = []
short_files = []
total_characters = 0

for file in files:
    text = file.read_text(
        encoding="utf-8"
    ).strip()

    relative = file.relative_to(WIKI_DIR)

    category = (
        relative.parts[0]
        if len(relative.parts) > 1
        else "sin_categoria"
    )

    categories[category] += 1
    total_characters += len(text)

    if not text:
        empty_files.append(str(relative))
    elif len(text) < 200:
        short_files.append(str(relative))

print("Caracteres totales:", total_characters)
print("Archivos vacios:", len(empty_files))
print("Archivos cortos (<200 caracteres):", len(short_files))

print("\nARTICULOS POR CATEGORIA:")
for category, count in sorted(categories.items()):
    print(f"{category}: {count}")

print("\nEJEMPLOS DE ARCHIVOS:")
for file in files[:5]:
    print("-", file.relative_to(WIKI_DIR))

print("\nEJEMPLO DE CONTENIDO:")
if files:
    sample = files[0]
    content = sample.read_text(
        encoding="utf-8"
    )

    print("Archivo:", sample.name)
    print(content[:700])

print("\nINDICE DE METADATOS:")
if INDEX_FILE.exists():
    index = json.loads(
        INDEX_FILE.read_text(encoding="utf-8")
    )

    print("Tipo:", type(index).__name__)

    if isinstance(index, dict):
        print("Claves:", list(index.keys())[:15])

        for key, value in list(index.items())[:2]:
            print(
                f"\nEjemplo {key}:",
                str(value)[:700]
            )

    elif isinstance(index, list):
        print("Entradas:", len(index))
        if index:
            print("Primera entrada:", str(index[0])[:700])

else:
    print("No se encontro wikipedia_index.json")

print("\nINSPECCION FINALIZADA")
