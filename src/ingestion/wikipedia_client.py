"""Sesión HTTP reutilizable para descargar fuentes; Wikipedia JSON usa wikipedia_structured."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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
