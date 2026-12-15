"""Extrae un JSON por TXT local de Wikipedia, sin descargar ni indexar nada.

Ejecutar con python src/preprocessing/extract_wikipedia_json.py.
La concatenación de raw_heading + text de todas las secciones reproduce el TXT.
El nivel 0 identifica el texto inicial sin título. Un nivel null significa que
el extracto en texto plano no conserva la profundidad del encabezado.
"""

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WIKI = Path("data/raw/wikipedia")
INDEX = Path("data/metadata/wikipedia_index.json")
OUTPUT = Path("data/processed/wikipedia_json")

HEADING = re.compile(r"[ \t]*(={2,6})(?!=)(.+?)(?<!=)\1[ \t]*")


@dataclass
class Article:
    path: str
    lines: list[str]
    headings: dict[int, tuple[str, int]]
    sha256: str
    plain_sha256: str


def read_article(path: Path, root: Path) -> Article:
    # read_text() con su configuración predeterminada convertiría CRLF a LF.
    raw = path.read_bytes()
    lines = raw.decode("utf-8").splitlines(keepends=True)
    headings = {}
    plain = []
    for i, line in enumerate(lines):
        body = line.rstrip("\r\n")
        match = HEADING.fullmatch(body.removeprefix("\ufeff") if i == 0 else body)
        if match and (title := match[2].strip()):
            headings[i] = (title, len(match[1]))
            # Solo para buscar copias equivalentes, sin modificar las líneas.
            line = title + line[len(body):]
        plain.append(line)
    normalized = "".join(plain).replace("\r\n", "\n").replace("\r", "\n")
    return Article(
        path=path.relative_to(root).as_posix(),
        lines=lines,
        headings=headings,
        sha256=hashlib.sha256(raw).hexdigest(),
        plain_sha256=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
    )


def plain_headings(lines):
    # exsectionformat=plain en ingestion/wikipedia.py. En estos extractos dos
    # líneas vacías preceden al título. Una sola también separa párrafos.
    headings = {}
    for i in range(2, len(lines)):
        if lines[i - 1].strip() or lines[i - 2].strip():
            continue
        title = lines[i].strip()
        if 0 < len(title) <= 150:
            headings[i] = (title, None)
    return headings


def make_sections(lines, headings, document_id):
    starts = sorted({0, *headings})
    sections = []
    parents = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        title, level = headings.get(start, (None, 0))
        text_start = start + 1 if title else start
        if level:
            while parents and parents[-1]["section_level"] >= level:
                parents.pop()

        section = {
            "section_id": f"wiki_{document_id}_s{index}",
            "section_index": index,
            "section_title": title,
            "section_level": level,
            "parent_section_id": parents[-1]["section_id"] if parents else None,
            "page": None,
            "raw_heading": lines[start] if title else "",
            "text": "".join(lines[text_start:end]),
        }
        sections.append(section)
        if level:
            parents.append(section)
    return sections


def match_metadata(article, copies, by_path):
    if article.path in by_path:
        return by_path[article.path], "path"
    candidates = [
        by_path[a.path] for a in copies
        if a.path in by_path and by_path[a.path].get("content_sha256") == a.sha256
    ]
    if len(candidates) == 1 and any(line.strip() for line in article.lines):
        return candidates[0], "normalized_text"
    return {}, None


def build_document(article, copies, by_path, id_counts):
    record, match = match_metadata(article, copies, by_path)
    # El mismo texto no demuestra la revisión ni la fecha de otra copia.
    expected = record.get("content_sha256")
    revision = record if match == "path" and expected in (None, article.sha256) else {}
    page_id = str(record["page_id"]) if record.get("page_id") is not None else None
    # Conservar los ID del chunking anterior sin colisiones entre copias.
    if match == "path" and page_id and id_counts[page_id] == 1:
        document_id = page_id
    else:
        path_hash = hashlib.sha256(article.path.encode("utf-8")).hexdigest()
        document_id = f"local_{path_hash[:16]}"

    # Solo se transfiere una jerarquía si coincide el texto completo línea
    # por línea tras retirar los delimitadores y normalizar los saltos.
    marked = [a for a in copies if a.headings]
    reference = article if article.headings else None
    if not reference and len(marked) == 1:
        reference = marked[0]
    headings = reference.headings if reference else plain_headings(article.lines)
    sections = make_sections(article.lines, headings, document_id)
    filename = Path(article.path).name
    return {
        "document_id": document_id,
        "document_type": "wikipedia",
        "document": record.get("title") or filename,
        "filename": filename,
        "document_path": article.path,
        "relative_path": article.path,
        "title": record.get("title"),
        "requested_title": revision.get("requested_title"),
        "source": record.get("source", "Wikipedia"),
        "topic": revision.get("topic"),
        "language": record.get("language"),
        "page_id": page_id,
        "page": None,
        "url": record.get("url"),
        "permanent_url": revision.get("permanent_url"),
        "revision_id": revision.get("revision_id"),
        "revision_timestamp": revision.get("revision_timestamp"),
        "downloaded_at_utc": revision.get("downloaded_at_utc"),
        "license": record.get("license"),
        "metadata_match": match,
        "metadata_source_path": record.get("file"),
        "content_sha256": article.sha256,
        "normalized_sha256": article.plain_sha256,
        "duplicate_candidates": [a.path for a in copies if a.path != article.path],
        "characters": sum(map(len, article.lines)),
        "heading_format": "wiki" if article.headings else "plain",
        "hierarchy_source": reference.path if reference else None,
        "total_sections": len(sections),
        "sections": sections,
    }


def write_document(doc, article, root):
    relative = Path(article.path).relative_to(WIKI).with_suffix(".json")
    dest = root / OUTPUT / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    saved = json.loads(dest.read_bytes())
    original = "".join(s["raw_heading"] + s["text"] for s in saved["sections"])
    if saved != doc or hashlib.sha256(original.encode("utf-8")).hexdigest() != article.sha256:
        raise ValueError("El JSON no reproduce el original")


def extract(root: Path = ROOT) -> int:
    files = sorted(
        p for p in (root / WIKI).rglob("*")
        if p.is_file() and p.suffix.lower() == ".txt"
    )
    if not files:
        raise FileNotFoundError(f"No hay TXT en {root / WIKI}")
    index = json.loads((root / INDEX).read_bytes()) if (root / INDEX).exists() else {}
    by_path = {Path(m["file"]).as_posix(): m for m in index.values()}
    id_counts = Counter(str(m.get("page_id")) for m in by_path.values())

    errors = []
    empty = []
    by_text = defaultdict(list)
    by_hash = defaultdict(list)
    for file in files:
        try:
            article = read_article(file, root)
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{file}: {exc}")
            continue
        if not any(line.strip() for line in article.lines):
            empty.append(article.path)
        expected = by_path.get(article.path, {}).get("content_sha256")
        if expected and expected != article.sha256:
            errors.append(f"{article.path}: SHA-256 distinto al del índice")
        by_text[article.plain_sha256].append(article)
        by_hash[article.sha256].append(article.path)

    written = 0
    total_sections = 0
    empty_sections = 0
    plain_only = 0
    by_page = defaultdict(list)
    for copies in by_text.values():
        for article in copies:
            doc = build_document(article, copies, by_path, id_counts)
            if doc["page_id"]:
                by_page[doc["page_id"]].append(article.path)
            if doc["metadata_match"] != "path":
                print("Sin ficha por ruta:", article.path, "->", doc["metadata_match"])
            try:
                write_document(doc, article, root)
            except (OSError, ValueError) as exc:
                errors.append(f"{article.path}: {exc}")
                continue
            written += 1
            total_sections += doc["total_sections"]
            empty_sections += sum(not s["text"].strip() for s in doc["sections"])
            if not doc["hierarchy_source"]:
                plain_only += 1

    print(f"TXT encontrados: {len(files)} | JSON verificados: {written}")
    print(f"Secciones: {total_sections} | Sin cuerpo propio: {empty_sections}")
    print(f"Documentos sin niveles recuperables: {plain_only}")
    print(f"Rutas en el índice: {len(by_path)} | page_id distintos recuperados: {len(by_page)}")
    for label, groups in (
        ("Duplicados exactos", by_hash.values()),
        ("Mismo texto normalizado", ([a.path for a in group] for group in by_text.values())),
        ("Mismo page_id", by_page.values()),
    ):
        duplicates = [paths for paths in groups if len(paths) > 1]
        print(f"{label}: {len(duplicates)} grupos")
        for paths in duplicates:
            print("  " + " | ".join(paths))
    print(f"TXT vacíos: {len(empty)} | Errores: {len(errors)}")
    for issue in empty + errors:
        print(" -", issue)
    return 1 if errors or empty else 0


if __name__ == "__main__":
    raise SystemExit(extract())
