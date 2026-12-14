"""Añade informes oficiales al corpus PDF local del RAG (sin indexar automáticamente).
Ejecutar desde raíz: python src/ingestion/download_missing_official_docs.py
"""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import hashlib
import json
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
META_DIR = ROOT / "data" / "metadata"
CATALOG = META_DIR / "official_reports_catalog.json"

# Catálogo ampliable: agregar documentos NUEVOS aquí sin modificar el RAG.
# Los informes originales pueden tener una fecha posterior al período que analizan.
SOURCES = [
    {
        "id": "oecd_germany_2016",
        "source": "oecd",
        "country": "Germany",
        "period": "2014-2016",
        "topics": ["GDP growth", "investment", "domestic demand"],
        "published": "2016-04-05",
        "filename": "OECD_Economic_Survey_Germany_2016.pdf",
        "url": "https://www.oecd.org/content/dam/oecd/en/publications/reports/2016/04/oecd-economic-surveys-germany-2016_g1g66cc4/eco_surveys-deu-2016-en.pdf",
    },
    {
        "id": "imf_argentina_second_review_2022",
        "source": "imf_country_reports",
        "country": "Argentina",
        "period": "2022",
        "topics": ["inflation", "monetary policy", "demand", "energy prices"],
        "published": "2022-09-26",
        "filename": "IMF_Argentina_Second_Review_2022.pdf",
        "url": "https://www.imf.org/-/media/files/publications/cr/2022/english/1argea2022003.pdf",
    },
    {
        "id": "imf_argentina_third_review_2022",
        "source": "imf_country_reports",
        "country": "Argentina",
        "period": "2022",
        "topics": ["inflation", "monetary policy", "exchange rate"],
        "published": "2022-12-22",
        "filename": "IMF_Argentina_Third_Review_2022.pdf",
        "url": "https://www.imf.org/-/media/files/publications/cr/2022/english/1argea2022004.pdf",
    },
    {
        "id": "cepal_argentina_2022",
        "source": "cepal",
        "country": "Argentina",
        "period": "2022",
        "topics": ["inflation", "GDP growth", "macroeconomic policies"],
        "published": "2022",
        "filename": "ECLAC_Preliminary_Overview_Argentina_2022_EN.pdf",
        "url": "https://repositorio.cepal.org/bitstream/handle/11362/48575/62/PO2022_Argentina_en.pdf",
    },
]


def download_pdf(source):
    dest = RAW_DIR / source["source"] / source["filename"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if dest.read_bytes()[:4] != b"%PDF":
            raise ValueError(f"El archivo existente no es PDF: {dest}")
        print(f"YA EXISTE: {dest.relative_to(ROOT)}")
        data = dest.read_bytes()
    else:
        req = Request(source["url"], headers={"User-Agent": "Mozilla/5.0 (academic research PDF ingestion)"})
        with urlopen(req, timeout=60) as response:
            data = response.read(60 * 1024 * 1024 + 1)
        if len(data) > 60 * 1024 * 1024:
            raise ValueError("El archivo supera el límite de 60 MB")
        if not data.startswith(b"%PDF"):
            raise ValueError("El servidor no ha devuelto un PDF válido")
        # Escribir de forma segura: un fallo nunca deja un PDF a medias.
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, suffix=".tmp") as temp:
            temp.write(data)
            tmp = Path(temp.name)
        tmp.replace(dest)
        print(f"DESCARGADO: {dest.relative_to(ROOT)} ({len(data):,} bytes)")

    return {
        **source,
        "relative_path": dest.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": len(data),
        "registered_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def main():
    META_DIR.mkdir(parents=True, exist_ok=True)
    existing = {}
    if CATALOG.exists():
        for item in json.loads(CATALOG.read_text(encoding="utf-8")):
            existing[item["id"]] = item

    failures = 0
    for source in SOURCES:
        try:
            existing[source["id"]] = download_pdf(source)
        except (HTTPError, URLError, OSError, ValueError, TimeoutError) as exc:
            failures += 1
            print(f"ERROR en {source['id']}: {type(exc).__name__}: {exc}")

    CATALOG.write_text(
        json.dumps(sorted(existing.values(), key=lambda x: x["id"]), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nCatálogo: {CATALOG.relative_to(ROOT)}")
    print(f"Fuentes registradas: {len(existing)}; fallos en esta ejecución: {failures}")
    print("IMPORTANTE: aún falta extraer texto, crear chunks y actualizar ChromaDB.")


if __name__ == "__main__":
    main()
