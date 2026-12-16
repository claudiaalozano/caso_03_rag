"""Create a complete experimental Wikipedia v3 chunk file without touching v2."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data/processed/chunks/wikipedia_chunks_v3.jsonl"
MODULE_PATH = Path(__file__).with_name("create_wikipedia_chunks_v2.py")


def load_base():
    spec = importlib.util.spec_from_file_location("wiki_chunking_base", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main() -> None:
    base = load_base()
    documents = base.load_documents(ROOT)
    chunks = base.create_chunks(documents)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                dir=OUTPUT.parent, delete=False) as file:
            temporary = Path(file.name)
            for chunk in chunks:
                file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
        base.validate(temporary, documents)
        temporary.replace(OUTPUT)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    print(f"Archivo v3 validado: {OUTPUT}")


if __name__ == "__main__":
    main()
