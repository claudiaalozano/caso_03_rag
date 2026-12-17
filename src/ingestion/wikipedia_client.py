"""Cliente reutilizable de la API oficial de Wikipedia, sin listas de prueba."""
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from urllib.parse import quote
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
API_URL = "https://en.wikipedia.org/w/api.php"
LICENSE = "CC BY-SA 4.0 (ver condiciones y atribución en Wikimedia)"

def slugify(title: str) -> str:
    text = unicodedata.normalize("NFKD", title)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")[:100] or "article"

def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": "EconomicHistoryRAG/1.0 (educational research; corpus expansion)",
        "Accept": "application/json",
    })
    s.mount("https://", HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",), respect_retry_after_header=True,
    )))
    return s

def fetch(s: requests.Session, title: str) -> dict:
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "titles": title, "redirects": "1", "prop": "extracts|revisions|info",
        "explaintext": "1", "exsectionformat": "wiki", "rvprop": "ids|timestamp",
        "rvlimit": "1", "inprop": "url", "maxlag": "5",
    }
    response = s.get(API_URL, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError(json.dumps(data["error"], ensure_ascii=False))
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        raise LookupError("missing page")
    page = pages[0]
    rev = (page.get("revisions") or [{}])[0]
    body = page.get("extract", "")
    if not body.strip() or not page.get("pageid") or not rev.get("revid"):
        raise ValueError("missing extract/pageid/revision")
    canonical = page["title"]
    return {
        "requested_title": title, "title": canonical, "page_id": int(page["pageid"]),
        "revision_id": int(rev["revid"]), "revision_timestamp": rev.get("timestamp"),
        "url": page.get("fullurl") or "https://en.wikipedia.org/wiki/" + quote(canonical.replace(" ", "_")),
        "permanent_url": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}",
        "language": "en", "source": "English Wikipedia", "license": LICENSE,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "content_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "characters": len(body), "text": body,
    }
