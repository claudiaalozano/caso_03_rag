"""Extrae PDF locales con páginas y jerarquía, sin crear chunks ni vectores."""
from pathlib import Path
import hashlib
import json
from src.preprocessing.pdf_structure import extract_structure

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"
OUTPUT = ROOT / "data/processed/pdf"


def main():
    for pdf_path in sorted(RAW.rglob("*.pdf")):
        source = pdf_path.parent.name
        destination = OUTPUT / source
        destination.mkdir(parents=True, exist_ok=True)
        fingerprint = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        document_id = 'pdf_' + fingerprint[:24]
        structure = extract_structure(pdf_path, document_id)
        result = dict(source=source, filename=pdf_path.name, document=pdf_path.name,
                      document_id=document_id, document_type='pdf', content_sha256=fingerprint,
                      document_path=pdf_path.relative_to(ROOT).as_posix(),
                      relative_path=pdf_path.relative_to(ROOT).as_posix(), **structure)
        target = destination / (pdf_path.stem + '.json')
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print('OK:', pdf_path.name, structure['total_pages'], 'páginas',
              structure['total_sections'], 'secciones', flush=True)


if __name__ == '__main__':
    main()
