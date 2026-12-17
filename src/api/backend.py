"""Adaptador HTTP del RAG. El navegador sólo recibe las fuentes citadas."""
import json
import re
from functools import lru_cache
from pathlib import Path, PureWindowsPath
from threading import Lock
from urllib.parse import urlsplit

from src.rag import rag_documental as rag

MAX_QUESTION = 1500
_lock = Lock()
WIKI_JSON = Path(__file__).resolve().parents[2] / "data/processed/wikipedia_json"


@lru_cache(maxsize=1)
def _wiki_sections():
    """Localizar secciones sin alterar el índice V1 ni consultar Wikipedia."""
    catalog = {}
    for path in WIKI_JSON.rglob("*.json"):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            url = doc.get("permanent_url")
            if not url or not doc.get("revision_id") or not doc.get("title"):
                continue
            text, spans = "", []
            for section in doc["sections"]:
                heading = section.get("raw_heading") or ""
                text += " ".join(heading.split()) + " "
                body = " ".join(section["text"].split())
                if body:
                    spans.append((len(text), len(text) + len(body), section.get("section_title")))
                    text += body + " "
            catalog[(url, doc["title"])] = (text, spans)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return catalog


def section_names(url, title, excerpt):
    entry = _wiki_sections().get((url, title))
    if not entry:
        return ""
    text, spans = entry
    passage = " ".join(excerpt.split())
    start = text.find(passage)
    if not passage or start < 0 or text.find(passage, start + 1) >= 0:
        return ""
    names = [name for a, b, name in spans if name and a < start + len(passage) and b > start]
    return " · ".join(dict.fromkeys(names))


def public_text(value):
    """Descartar directorios de archivos locales incluso en las fichas de DuckDB."""
    lines = []
    for line in str(value or "").splitlines():
        if re.search(r"(?i)(?:[a-z]:[\\/]|\\\\|file://)", line):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def as_list(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    return value if isinstance(value, list) else []


def citation(meta, excerpt=""):
    name = meta.get("document") or meta.get("title") or ""
    title = public_text(PureWindowsPath(name).name)
    pdf = meta.get("document_type") == "pdf" or title.lower().endswith(".pdf")
    page = meta.get("page")
    labels = [str(x) for x in as_list(meta.get("section_path")) if x]
    if not labels and meta.get("section_title"):
        labels.append(meta["section_title"])
    section = " › ".join(labels)
    if not section and meta.get('chapter_title'):
        section = meta['chapter_title']
    chapter = meta.get('chapter_title')
    if meta.get('structure_confidence')=='review_required':
        # El título literal se conserva; la jerarquía inferida no se publica como confirmada.
        section=meta.get('section_title') or ''
        chapter=None
    url = meta.get('section_url') or meta.get("permanent_url") or meta.get("url") or ""
    if not re.fullmatch(r"https?://[^\s\\]+", url) or not urlsplit(url).hostname:
        url = ""
    if not section and meta.get("document_type") == "wikipedia" and url and excerpt:
        section = section_names(url, title, excerpt)
    return {
        "title": title, "source": public_text(meta.get("source")),
        "page": page if pdf and type(page) is int and page > 0 else None,
        "section": public_text(section), "chapter": public_text(chapter),
        "structure_status": public_text(meta.get('structure_confidence') or meta.get('structure_status')),
        "url": url,
    }


def answer(question):
    with _lock:
        text, selected, cited = rag.ask_rag(question)
    refusal = {"text": rag.REFUSAL, "passages": []}
    if not cited or public_text(text) != text:
        rag.debug('Sin citas aprobadas' if not cited else 'Texto no publicable en Flask')
        return refusal
    validated, checked = rag.validate_citations(text, selected)
    if validated == rag.REFUSAL or checked != cited:
        rag.debug('Las referencias finales no coinciden en Flask')
        return refusal
    passages = []
    for i, item in enumerate(selected, 1):
        label = f"F{i}"
        if label not in cited:
            continue
        meta = item["metadata"]
        source = citation(meta, item["text"])
        excerpt = public_text(item["text"])
        if not source["title"] or not excerpt:
            rag.debug('Fuente sin título o pasaje publicable:', label)
            return refusal
        passages.append({"id": label, "text": excerpt, "sources": [source],
                         "kind": meta.get("document_type", "")})
    return {"text": text, "passages": passages}
