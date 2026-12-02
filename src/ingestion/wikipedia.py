import requests
from pathlib import Path

# Carpeta donde guardaremos los artículos
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "raw" / "wikipedia"

OUTPUT.mkdir(parents=True, exist_ok=True)

# API de Wikipedia en inglés
URL = "https://en.wikipedia.org/w/api.php"

params = {
    "action": "query",
    "format": "json",
    "titles": "Great Depression",
    "prop": "extracts",
    "explaintext": 1,
    "redirects": 1
}

headers = {
    "User-Agent": "EconomicHistoryRAG/1.0 (academic project)"
}

response = requests.get(
    URL,
    params=params,
    headers=headers,
    timeout=30
)

response.raise_for_status()

data = response.json()

for page in data["query"]["pages"].values():

    if "missing" in page:
        raise ValueError("El artículo no existe")

    texto = page.get("extract", "")

    archivo = OUTPUT / "Great_Depression.txt"

    archivo.write_text(texto, encoding="utf-8")

    print(f"Artículo guardado: {archivo}")
    print(f"Caracteres descargados: {len(texto)}")