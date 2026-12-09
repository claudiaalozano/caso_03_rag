"""Descarga artículos de Wikipedia EN para un RAG de historia económica.

Ejecutar desde la raíz del proyecto: python src/ingestion/wikipedia.py
Opciones: --limit 5 (prueba), --force (actualizar), --delay 1.5
Conserva el extracto de MediaWiki tal cual; no reescribe su texto.
"""

import argparse
import csv
import hashlib
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
TEXT_DIR = ROOT / "data" / "raw" / "wikipedia"
META_DIR = ROOT / "data" / "metadata"
API_URL = "https://en.wikipedia.org/w/api.php"
LICENSE = "CC BY-SA 4.0 (ver condiciones y atribución en Wikimedia)"

# 100 títulos candidatos; las redirecciones y las páginas inexistentes se verifican con la API.
ARTICLES = {
    "crises_and_recessions": [
        "Great Depression", "Wall Street Crash of 1929", "Panic of 1907",
        "Great Recession", "Financial crisis of 2007–2008", "European debt crisis",
        "Asian financial crisis", "1998 Russian financial crisis", "1998–2002 Argentine great depression",
        "Latin American debt crisis", "Savings and loan crisis", "Dot-com bubble",
        "COVID-19 recession", "2021–2023 inflation surge", "2000s United States housing bubble",
    ],
    "monetary_systems": [
        "Gold standard", "Bretton Woods system", "Bretton Woods Conference",
        "Nixon shock", "Smithsonian Agreement", "Plaza Accord",
        "International monetary system", "Monetary policy", "Quantitative easing",
        "Hyperinflation in the Weimar Republic", "1973–1975 recession",
        "1973 oil crisis", "1979 oil crisis", "Volcker shock", "Petrodollar recycling",
    ],
    "wars_and_reconstruction": [
        "Economic history of World War I", "Economic history of World War II",
        "World War I reparations", "Great Depression in the United States",
        "Marshall Plan", "Post–World War II economic expansion",
        "Reconstruction of Germany", "Japanese economic miracle",
        "Korean War", "Cold War", "Oil crisis", "War economy",
    ],
    "economic_history_by_country": [
        "Economic history of Spain", "Spanish economic miracle", "Economy of Spain",
        "Economic history of the United States", "Economic history of the United Kingdom",
        "Economic history of Germany", "Economic history of France",
        "Economic history of Italy", "Economic history of Japan",
        "Economic history of China (1949–present)", "Chinese economic reform",
        "Economic history of India", "Economic history of Russia",
        "Economic history of Brazil", "Economic history of Argentina",
        "Economic history of Mexico", "Economic history of South Korea",
        "Economic history of the Soviet Union", "Economy of the Soviet Union",
        "1977 Spanish general election","Economic history of Portugal",
    ],
    "global_trade_and_development": [
        "Globalization", "Economic globalization", "International trade",
        "Great Divergence", "Industrial Revolution", "Second Industrial Revolution",
        "Third Industrial Revolution", "Import substitution industrialization",
        "Washington Consensus", "Structural adjustment", "Deindustrialization",
        "History of economic thought", "History of capitalism",
        "Foreign direct investment", "General Agreement on Tariffs and Trade",
    ],
    "institutions_and_europe": [
        "International Monetary Fund", "World Bank", "World Trade Organization",
        "Bank for International Settlements", "Federal Reserve",
        "European Central Bank", "European Monetary System", "Eurozone",
        "European Economic Community", "European Union", "Maastricht Treaty",
        "Economic and Monetary Union of the European Union",
        "History of the euro",
    ],
    "economics_and_labour": [
        "Gross domestic product", "Inflation", "Deflation", "Unemployment",
        "Economic growth", "Business cycle", "Public debt",
        "Balance of payments", "Purchasing power parity", "Income inequality",
    ],
}


def slugify(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title)
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    slug = re.sub(r"[^A-Za-z0-9]+", "_", normalized).strip("_")
    return slug[:110] or "article"


def session_with_retry() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "EconomicHistoryRAG-StudentProject/1.0 (https://github.com/claudiaalozano/caso_03_rag; educational research)",
        "Accept": "application/json",
    })
    retries = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))
    return session


def fetch_article(session: requests.Session, title: str) -> dict:
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "titles": title, "redirects": "1",
        "prop": "extracts|revisions|info",
        "explaintext": "1", "exsectionformat": "plain",
        "rvprop": "ids|timestamp", "rvlimit": "1",
        "inprop": "url", "maxlag": "5",
    }
    response = session.get(API_URL, params=params, timeout=45)
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(f"Wikipedia API: {data['error']}")
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") is True:
        raise ValueError(f"Artículo inexistente: {title}")
    page = pages[0]
    content = page.get("extract", "")
    if not content.strip():
        raise ValueError(f"Artículo sin texto: {title}")
    revision = (page.get("revisions") or [{}])[0]
    resolved = page["title"]
    return {
        "requested_title": title,
        "title": resolved,
        "page_id": page.get("pageid"),
        "revision_id": revision.get("revid"),
        "revision_timestamp": revision.get("timestamp"),
        "url": page.get("fullurl") or "https://en.wikipedia.org/wiki/" + quote(resolved.replace(" ", "_")),
        "permanent_url": f"https://en.wikipedia.org/w/index.php?oldid={revision['revid']}" if revision.get("revid") else None,
        "language": "en",
        "source": "English Wikipedia",
        "license": LICENSE,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "content_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        "characters": len(content),
        "text": content,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="Descargar solo los primeros N artículos (0=todos)")
    parser.add_argument("--force", action="store_true", help="Volver a consultar y reemplazar artículos existentes")
    parser.add_argument("--delay", type=float, default=1.5, help="Segundos mínimos entre consultas")
    args = parser.parse_args()

    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [(topic, title) for topic, titles in ARTICLES.items() for title in titles]
    if args.limit > 0:
        jobs = jobs[:args.limit]
    total = sum(len(v) for v in ARTICLES.values())
    print(f"Artículos candidatos: {total}; a procesar ahora: {len(jobs)}")
    print(f"Destino: {TEXT_DIR}")

    session = session_with_retry()
    successes = 0
    skipped = 0
    failures = []
    index_path = META_DIR / "wikipedia_index.json"
    previous = {}
    if index_path.exists():
        try:
            previous = json.loads(index_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            previous = {}

    index = dict(previous)
    for i, (topic, title) in enumerate(jobs, 1):
        key = f"{topic}/{title}"
        old = index.get(key, {})
        if old.get("file") and (ROOT / old["file"]).exists() and not args.force:
            skipped += 1
            print(f"[{i}/{len(jobs)}] YA EXISTE {title}")
            continue
        try:
            article = fetch_article(session, title)
            # PageID evita colisiones y mantiene estable el identificador ante cambios de título.
            filename = f"{article['page_id']}_{slugify(article['title'])}.txt"
            relative = Path("data") / "raw" / "wikipedia" / topic / filename
            destination = ROOT / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(article.pop("text"), encoding="utf-8", newline="")
            article["file"] = relative.as_posix()
            article["topic"] = topic
            index[key] = article
            successes += 1
            print(f"[{i}/{len(jobs)}] OK {title}: {article['characters']} caracteres")
        except (requests.RequestException, ValueError, RuntimeError) as err:
            failures.append({"title": title, "topic": topic, "error": str(err)})
            print(f"[{i}/{len(jobs)}] ERROR {title}: {err}")
        finally:
            # Guardado progresivo: permite reanudar después de cerrar la terminal.
            index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
            if i < len(jobs):
                time.sleep(max(args.delay, 0.5))

    failures_path = META_DIR / "wikipedia_failed.json"
    failures_path.write_text(json.dumps(failures, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResultado: {successes} descargados, {skipped} existentes, {len(failures)} errores.")
    print(f"Metadatos: {index_path.relative_to(ROOT)}")
    if failures:
        print(f"Artículos pendientes: {failures_path.relative_to(ROOT)}")
    print("IMPORTANTE: los extractos son capturas locales de Wikipedia; no se consulta Wikipedia durante las preguntas del RAG.")


if __name__ == "__main__":
    main()
