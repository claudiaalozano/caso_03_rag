"""Crea y valida wikipedia_chunks_v2.jsonl a partir de los JSON de Wikipedia.

Ejecutar con python src/chunking/create_wikipedia_chunks_v2.py.
chunk_index y los intervalos [inicio, fin) son relativos al cuerpo de la sección.
El primer chunk de cada sección guarda sus separadores exteriores. El primero
de cada documento guarda las secciones sin cuerpo en sections_without_chunks.
additional_sources contiene las otras procedencias del mismo texto literal.
"""

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
INPUT = Path("data/processed/wikipedia_json")
OUTPUT = Path("data/processed/chunks/wikipedia_chunks_v2.jsonl")
CHUNK_SIZE = 550
OVERLAP = 90

DOCUMENT_FIELDS = (
    "document_id", "document_type", "document", "document_path", "title",
    "requested_title", "source", "topic", "language", "license", "page_id",
    "url", "permanent_url", "revision_id", "revision_timestamp", "downloaded_at_utc",
    "content_sha256", "heading_format", "hierarchy_source", "duplicate_candidates",
    "metadata_match", "metadata_source_path", "json_path",
)
SECTION_FIELDS = (
    "section_id", "section_index", "section_title", "section_level",
    "parent_section_id", "raw_heading",
)


def load_documents(root):
    """Agrupa solo copias del mismo artículo con todos los títulos y cuerpos iguales."""
    groups = defaultdict(list)
    paths = sorted((root / INPUT).rglob("*.json"))
    if not paths:
        raise FileNotFoundError(f"No hay JSON en {root / INPUT}")
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["json_path"] = path.relative_to(root).as_posix()
        sections = doc["sections"]
        original = "".join(s["raw_heading"] + s["text"] for s in sections)
        if not original.strip() or len(sections) != doc["total_sections"]:
            raise ValueError(f"{path}: documento vacío o secciones incompletas")
        if hashlib.sha256(original.encode("utf-8")).hexdigest() != doc["content_sha256"]:
            raise ValueError(f"{path}: texto distinto al de la extracción")
        if doc["document_type"] != "wikipedia" or doc["page"] is not None:
            raise ValueError(f"{path}: se esperaba Wikipedia sin página física")
        for i, section in enumerate(sections):
            if section["section_index"] != i or section["page"] is not None:
                raise ValueError(f"{path}: índice o página incorrectos en la sección {i}")
        signature = tuple(
            (s["section_title"], s["text"].replace("\r\n", "\n")) for s in sections
        )
        groups[doc["page_id"] or doc["document_id"], signature].append(doc)

    documents = []
    for copies in groups.values():
        # La copia con ficha y revisión verificables tiene prioridad.
        chosen = max(
            copies, key=lambda d: (bool(d["revision_id"]), d["metadata_match"] == "path")
        )
        for other in copies:
            if other is not chosen:
                print("Copia equivalente:", other["json_path"], "->", chosen["json_path"])
        documents.append(chosen)
    print(f"JSON leídos: {len(paths)} | Copias equivalentes: {len(paths) - len(documents)}")
    return documents


def only_headings(section):
    text = section["text"].strip()
    if not text or text == section["section_title"]:
        return True
    if all(
        re.fullmatch(r"(={2,6})[^=].*?\1", line.strip())
        for line in text.splitlines() if line.strip()
    ):
        return True
    # Algunos índices y bibliografías en formato plain solo contienen rótulos
    # aislados por líneas en blanco. Se guardan completos en los metadatos.
    blocks = re.split(r"(?:\r?\n[ \t]*){2,}", text)
    return (
        section["section_title"] in ("See also", "Bibliography")
        and len(blocks) > 1
        and all(re.fullmatch(r"[A-Z][\w-]*(?: [\w-]+){0,2}:?", b) for b in blocks)
    )


def windows(text):
    """Corta en palabras completas sin normalizar espacios ni saltos internos."""
    words = list(re.finditer(r"\S+", text))
    for start in range(0, len(words), CHUNK_SIZE - OVERLAP):
        end = min(start + CHUNK_SIZE, len(words))
        yield start, end, words[start].start(), words[end - 1].end()
        if end == len(words):
            break


def section_metadata(doc):
    common = {key: doc[key] for key in DOCUMENT_FIELDS}
    paths = {}
    for section in doc["sections"]:
        parent = section["parent_section_id"]
        titles = paths[parent] if parent else []
        if section["section_title"]:
            titles = titles + [section["section_title"]]
        paths[section["section_id"]] = titles
        yield section, {
            **common,
            **{key: section[key] for key in SECTION_FIELDS},
            "section_path": titles,
            "page": section["page"] if section["page"] is not None else doc["page"],
        }


def create_chunks(documents):
    # Un pasaje literal compartido por varios artículos se almacena una vez.
    # Cada aparición conserva su propia referencia y sus intervalos originales.
    by_text = {}
    for doc in documents:
        skipped = {s["section_id"]: s for s in doc["sections"] if only_headings(s)}
        first = True
        for section, metadata in section_metadata(doc):
            if section["section_id"] in skipped:
                continue
            body = section["text"]
            for index, (start, end, left, right) in enumerate(windows(body)):
                text = body[left:right]
                source = {
                    **metadata,
                    "chunk_id": f"{section['section_id']}_c{index}",
                    "chunk_index": index,
                    "word_start": start,
                    "word_end": end,
                    "char_start": left,
                    "char_end": right,
                }
                if start == 0:
                    source["leading_whitespace"] = body[:left]
                    source["trailing_whitespace"] = body[len(body.rstrip()):]
                if first:
                    source["sections_without_chunks"] = list(skipped.values())
                    first = False
                if text in by_text:
                    by_text[text]["additional_sources"].append(source)
                else:
                    by_text[text] = {**source, "text": text, "additional_sources": []}
        if first:
            raise ValueError(f"Documento sin cuerpo textual: {doc['json_path']}")
    return by_text.values()


def validate_section(rows, section, metadata):
    """Reconstruye el cuerpo eliminando solo los caracteres solapados."""
    rows.sort(key=lambda item: item[0]["chunk_index"])
    first = rows[0][0]
    body = first["leading_whitespace"]
    previous = None
    for i, (source, text) in enumerate(rows):
        cid = source["chunk_id"]
        if any(source[k] != value for k, value in metadata.items()):
            raise ValueError(f"{cid}: metadatos distintos al JSON")
        if source["chunk_index"] != i or cid != f"{section['section_id']}_c{i}":
            raise ValueError(f"{cid}: identificador o índice incorrecto")
        start, end = source["word_start"], source["word_end"]
        left, right = source["char_start"], source["char_end"]
        words = text.split()
        if end - start != len(words) or section["text"][left:right] != text:
            raise ValueError(f"{cid}: intervalo o texto incorrecto")
        if previous is None:
            if start != 0 or left != len(body):
                raise ValueError(f"{cid}: comienzo incompleto")
        else:
            prev_source, prev_text = previous
            if (
                prev_source["word_end"] - start != OVERLAP
                or prev_text.split()[-OVERLAP:] != words[:OVERLAP]
                or len(words) <= OVERLAP
                or not left < len(body) < right
                or len(text[:len(body) - left].split()) != OVERLAP
            ):
                raise ValueError(f"{cid}: solapamiento incorrecto")
        body += text[len(body) - left:]
        previous = source, text
    body += first["trailing_whitespace"]
    if body != section["text"]:
        raise ValueError(f"{section['section_id']}: texto incompleto")
    return body


def validate(path, documents):
    by_section = defaultdict(list)
    skipped = {}
    ids = set()
    texts = set()
    sizes = []
    with path.open(encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            row = json.loads(line)
            text = row["text"]
            size = len(text.split())
            if not 1 <= size <= CHUNK_SIZE or text in texts:
                raise ValueError(f"Línea {number}: texto vacío, largo o duplicado")
            texts.add(text)
            sizes.append(size)
            for source in [row, *row["additional_sources"]]:
                cid = source["chunk_id"]
                if cid in ids:
                    raise ValueError(f"ID de chunk repetido: {cid}")
                ids.add(cid)
                # index_chunks.py convierte los ID en cadenas. Nunca enviar
                # valores ausentes que acabarían convertidos en la cadena 'None'.
                for key in ("source", "document_path", "title", "permanent_url"):
                    if not isinstance(source.get(key), str) or not source[key].strip():
                        raise ValueError(f"{cid}: falta {key} para index_chunks.py")
                for key in ("page_id", "revision_id"):
                    value = str(source.get(key))
                    if not value.isdecimal() or int(value) <= 0:
                        raise ValueError(f"{cid}: {key} no válido para index_chunks.py")
                by_section[source["section_id"]].append((source, text))
                for section in source.get("sections_without_chunks", []):
                    sid = section["section_id"]
                    if sid in skipped:
                        raise ValueError(f"{sid}: encabezado repetido")
                    skipped[sid] = section

    n_sections = len(by_section)
    n_skipped = len(skipped)
    for doc in documents:
        parts = []
        for section, metadata in section_metadata(doc):
            sid = section["section_id"]
            if only_headings(section):
                saved = skipped.pop(sid, None)
                if saved != section:
                    raise ValueError(f"{sid}: encabezado sin conservar")
                parts.extend((saved["raw_heading"], saved["text"]))
            else:
                rows = by_section.pop(sid, None)
                if not rows:
                    raise ValueError(f"{sid}: faltan chunks")
                body = validate_section(rows, section, metadata)
                parts.extend((rows[0][0]["raw_heading"], body))
        digest = hashlib.sha256("".join(parts).encode("utf-8")).hexdigest()
        if digest != doc["content_sha256"]:
            raise ValueError(f"{doc['json_path']}: reconstrucción incorrecta")
    if by_section or skipped:
        raise ValueError("Secciones sin correspondencia en los JSON")

    print(f"Documentos reconstruidos: {len(documents)} | Secciones con texto: {n_sections}")
    print(f"Secciones conservadas solo como metadatos: {n_skipped}")
    print(f"Chunks únicos: {len(texts)} | Procedencias adicionales: {len(ids) - len(texts)}")
    print(f"Palabras por chunk: {min(sizes)} a {max(sizes)}")
    print(f"Solapamientos verificados de {OVERLAP} palabras: {len(ids) - n_sections}")


def main(root=ROOT):
    documents = load_documents(root)
    chunks = create_chunks(documents)
    output = root / OUTPUT
    output.parent.mkdir(parents=True, exist_ok=True)
    file = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False,
    )
    temp = Path(file.name)
    try:
        with file:
            for chunk in chunks:
                file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
        validate(temp, documents)
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)
    print("Archivo validado:", output)


if __name__ == "__main__":
    main()
