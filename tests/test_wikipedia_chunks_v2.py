import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from src.chunking.create_wikipedia_chunks_v2 import (
    INPUT, OUTPUT, load_documents, main, validate, windows,
)
from src.preprocessing.extract_wikipedia_json import INDEX, WIKI, extract


class WikipediaChunksTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = self.root / OUTPUT
        self.output.parent.mkdir(parents=True)
        self.old = self.output.with_name("wikipedia_chunks.jsonl")
        self.old.write_bytes(b"v1")
        self.enterContext(redirect_stdout(io.StringIO()))

    def prepare(self, texts):
        index = {}
        for i, text in enumerate(texts, 1):
            path = WIKI / "topic" / f"{i}.txt"
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_bytes(text.encode("utf-8"))
            index[str(i)] = {
                "file": path.as_posix(),
                "page_id": i,
                "revision_id": 100 + i,
                "title": f"Article {i}",
                "source": "English Wikipedia",
                "permanent_url": f"https://en.wikipedia.org/w/index.php?oldid={100 + i}",
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            }
        (self.root / INDEX).parent.mkdir(parents=True)
        (self.root / INDEX).write_text(json.dumps(index), encoding="utf-8")
        self.assertEqual(extract(self.root), 0)

    def rows(self):
        return [json.loads(line) for line in self.output.read_text(encoding="utf-8").splitlines()]

    def test_exact_boundaries(self):
        for count, expected in [(0, 0), (1, 1), (550, 1), (551, 2), (1010, 2), (1011, 3)]:
            parts = list(windows("word " * count))
            self.assertEqual(len(parts), expected)
            for i, (start, end, _, _) in enumerate(parts):
                self.assertEqual((start, end), (460 * i, min(count, 460 * i + 550)))

    def test_reconstruction_hierarchy_and_stability(self):
        body = " \t".join(f"año{i}" for i in range(1011))
        self.prepare([f"Intro\r\n== History ==\r\n=== Crisis ===\r\n{body}\r\n== End ==\r\nFin"])
        main(self.root)
        before = self.output.read_bytes()
        intro, first, second, third, last = self.rows()
        self.assertEqual(first["section_path"], ["History", "Crisis"])
        self.assertEqual(first["section_level"], 3)
        self.assertEqual(first["parent_section_id"], "wiki_1_s1")
        self.assertEqual(intro["sections_without_chunks"][0]["section_title"], "History")
        self.assertEqual(first["text"].split()[-90:], second["text"].split()[:90])
        self.assertEqual(second["text"].split()[-90:], third["text"].split()[:90])
        self.assertIn(" \t", first["text"])
        self.assertEqual((last["chunk_index"], last["word_start"], last["text"]), (0, 0, "Fin"))
        self.assertTrue(all(row["page"] is None for row in self.rows()))
        main(self.root)
        self.assertEqual(self.output.read_bytes(), before)
        self.assertEqual(self.old.read_bytes(), b"v1")

    def test_duplicate_document_and_shared_passage(self):
        extra = self.root / WIKI / "copy.txt"
        extra.parent.mkdir(parents=True)
        extra.write_bytes(b"Intro\r\n== Notes ==\r\nShared.")
        self.prepare(["Intro\nNotes\nShared.", "Other\n== Source ==\n\nShared.\n"])
        main(self.root)
        rows = self.rows()
        self.assertEqual(len(rows), 3)
        shared = next(row for row in rows if row["text"] == "Shared.")
        self.assertEqual(shared["document_id"], "1")
        self.assertEqual(shared["revision_id"], 101)
        self.assertEqual(shared["section_level"], 2)
        other, = shared["additional_sources"]
        self.assertEqual(other["section_title"], "Source")
        self.assertEqual(other["document_id"], "2")
        self.assertEqual(other["revision_id"], 102)

    def test_rejects_missing_page_id_without_replacing_output(self):
        self.prepare(["Text"])
        path = self.root / INPUT / "topic" / "1.json"
        doc = json.loads(path.read_bytes())
        doc["page_id"] = None
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.output.write_bytes(b"previous")
        with self.assertRaisesRegex(ValueError, "page_id"):
            main(self.root)
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(self.old.read_bytes(), b"v1")

    def test_invalid_overlap_and_incomplete_document(self):
        self.prepare([" ".join(str(i) for i in range(620))])
        main(self.root)
        docs = load_documents(self.root)
        first, second = self.rows()
        second["word_start"] += 1
        second["word_end"] += 1
        self.output.write_text(json.dumps(first) + "\n" + json.dumps(second), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "solapamiento"):
            validate(self.output, docs)
        self.output.write_text(json.dumps(first), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "texto incompleto"):
            validate(self.output, docs)
