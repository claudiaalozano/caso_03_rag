import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from src.preprocessing.extract_wikipedia_json import INDEX, OUTPUT, WIKI, extract


class WikipediaExtractionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def add_txt(self, name, text):
        path = self.root / WIKI / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def add_record(self, path):
        index = self.root / INDEX
        index.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "file": path.relative_to(self.root).as_posix(),
            "title": "Crisis",
            "language": "en",
            "page_id": 45,
            "revision_id": 123,
            "content_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        index.write_text(json.dumps({"article": record}), encoding="utf-8")

    def run_extraction(self, expected_status=0):
        with redirect_stdout(io.StringIO()) as output:
            status = extract(self.root)
        self.assertEqual(status, expected_status, output.getvalue())

    def read_doc(self, name):
        return json.loads((self.root / OUTPUT / name).read_bytes())

    def test_hierarchy_and_exact_utf8_roundtrip(self):
        text = (
            "Año 1931 – €\r\n== Overview ==\r\n=== Causes ===\nCrisis\n"
            "===== Más =====\nα\n=== Causes ===\n== Fin ==\nSin salto final"
        )
        self.add_txt("a/b/articulo.TXT", text)
        self.run_extraction()
        doc = self.read_doc("a/b/articulo.json")
        sections = doc["sections"]
        self.assertEqual([s["section_level"] for s in sections], [0, 2, 3, 5, 3, 2])
        ids = [s["section_id"] for s in sections]
        self.assertEqual(len(set(ids)), len(sections))
        self.assertEqual(
            [s["parent_section_id"] for s in sections],
            [None, None, ids[1], ids[2], ids[1], None],
        )
        self.assertEqual("".join(s["raw_heading"] + s["text"] for s in sections), text)
        self.assertIsNone(doc["page"])
        self.assertTrue(all(s["page"] is None for s in sections))
        self.assertIsNone(doc["revision_id"])
        self.run_extraction()
        self.assertEqual(doc, self.read_doc("a/b/articulo.json"))

    def test_plain_headings_without_guessed_levels(self):
        self.add_txt("plain.txt", "Inicio\n\nOtro párrafo\n\n\nHistory\nTexto\n\n\nReferences")
        self.run_extraction()
        sections = self.read_doc("plain.json")["sections"]
        self.assertEqual([s["section_title"] for s in sections], [None, "History", "References"])
        self.assertIsNone(sections[1]["section_level"])
        self.assertIsNone(sections[2]["parent_section_id"])
        self.assertEqual(sections[2]["text"], "")

    def test_equivalent_copies_share_hierarchy_but_not_revision(self):
        source = self.add_txt("topic/45_Crisis.txt", "Intro\nHistory\nText")
        self.add_record(source)
        self.add_txt("Crisis.txt", "Intro\r\n== History ==\r\nText")
        self.run_extraction()
        indexed = self.read_doc("topic/45_Crisis.json")
        extra = self.read_doc("Crisis.json")
        self.assertEqual(indexed["document_id"], "45")
        self.assertNotEqual(indexed["document_id"], extra["document_id"])
        self.assertEqual(extra["page_id"], "45")
        self.assertEqual(extra["metadata_match"], "normalized_text")
        self.assertEqual(indexed["revision_id"], 123)
        self.assertIsNone(extra["revision_id"])
        self.assertEqual(indexed["hierarchy_source"], extra["document_path"])
        self.assertEqual(indexed["sections"][1]["section_level"], 2)
        self.assertEqual(indexed["sections"][1]["raw_heading"], "History\n")
        self.assertEqual(extra["duplicate_candidates"], [indexed["document_path"]])

    def test_exact_duplicates_and_unreadable_or_empty_files(self):
        self.add_txt("a/test.txt", "Mismo texto")
        self.add_txt("b/test.txt", "Mismo texto")
        self.add_txt("empty.txt", " \n")
        self.add_txt("bad.txt", "").write_bytes(b"\xff")
        self.run_extraction(expected_status=1)
        a = self.read_doc("a/test.json")
        b = self.read_doc("b/test.json")
        self.assertEqual(a["duplicate_candidates"], [b["document_path"]])
        self.assertNotEqual(a["document_id"], b["document_id"])
        self.assertEqual(self.read_doc("empty.json")["sections"][0]["text"], " \n")
        self.assertFalse((self.root / OUTPUT / "bad.json").exists())

    def test_changed_text_does_not_inherit_revision(self):
        source = self.add_txt("changed.txt", "Primera versión")
        self.add_record(source)
        self.add_txt("changed.txt", "Segunda versión")
        self.run_extraction(expected_status=1)
        doc = self.read_doc("changed.json")
        self.assertIsNone(doc["revision_id"])
        self.assertEqual(doc["sections"][0]["text"], "Segunda versión")
