import json
import unittest

import numpy as np

from src.embeddings import generate_embeddings_v2 as e5


class EmbeddingTests(unittest.TestCase):
    def test_bad_vectors(self):
        x = np.eye(2, e5.DIM, dtype=np.float32)
        e5.check_vectors(x, 2)
        for bad in (x[:, :-1], x.astype(float), x[:0], x * 0, x * 2,
                    np.full_like(x, np.nan), np.full_like(x, np.inf)):
            with self.assertRaises(ValueError):
                e5.check_vectors(bad, 2)

    def test_scalar_projection(self):
        meta = {"page": None, "section_path": ["A", "B"], "section_level": 3,
                "additional_sources": [{"page": None, "title": "España"}]}
        flat = e5.chroma_metadata(meta)
        self.assertNotIn("page", flat)
        self.assertEqual(flat["section_level"], 3)
        for key in ("section_path", "additional_sources"):
            self.assertEqual(json.loads(flat[key]), meta[key])
        self.assertIsNone(meta["page"])

    def test_prefix(self):
        pdf = {"source": "ECB", "document": "Report", "page": 12, "document_type": "pdf"}
        self.assertEqual(e5.prefix(pdf), "passage: Source: ECB. Document: Report. Page: 12. ")
        wiki = {"source": "Wikipedia", "title": "A", "section_path": ["B", "C"],
                "section_title": "C", "document_type": "wikipedia", "page": None}
        self.assertIn("Section: B > C.", e5.prefix(wiki))
        wiki.update(section_title=None, section_path=[])
        self.assertEqual(e5.prefix(wiki), "passage: Source: Wikipedia. Article: A. ")


@unittest.skipUnless((e5.OUT / "manifest.jsonl").exists(), "Requiere los lotes locales")
class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = e5.load_model()

    def test_replay_and_vectors(self):
        report = e5.validate(self.model.tokenizer)
        self.assertEqual(report["chunks"], {"pdf": 6399, "wikipedia": 3165})
        self.assertEqual(report["documents"], {"pdf": 38, "wikipedia": 100})
        self.assertEqual(report["embeddings"], report["unique_ids"])
        self.assertEqual(report["embeddings"], sum(report["segments"].values()))
        self.assertLessEqual(report["max_input_tokens"], 512)
        self.assertEqual(report["dimension"], 384)

    def test_overlap_and_original_text(self):
        text = "España – Japón 1931.\n\n" * 250
        parts = list(e5.segments(self.model.tokenizer, "passage: Source: A. ", text))
        self.assertGreater(len(parts), 1)
        recovered = ""
        for i, (part, start, end, left, right, length) in enumerate(parts):
            self.assertEqual(text[left:right], part)
            self.assertLessEqual(length, 512)
            if i:
                self.assertEqual(parts[i - 1][2] - start, 60)
            recovered += part[len(recovered) - left:]
        self.assertEqual(recovered, text)

    def test_sample_reencoded(self):
        samples = {}
        with (e5.OUT / "manifest.jsonl").open(encoding="utf-8") as file:
            for line in file:
                row = json.loads(line)
                meta = row["metadata"]
                if meta["document_type"] == "pdf":
                    samples.setdefault("pdf", row)
                elif meta["additional_sources"]:
                    samples.setdefault("shared", row)
                elif meta["section_level"] == 4:
                    samples.setdefault("subsection", row)
                if len(samples) == 3:
                    break
        self.assertEqual(len(samples), 3)
        for row in samples.values():
            saved = np.load(e5.OUT / row["vector_file"])[row["vector_row"]]
            actual = self.model.encode([row["prefix"] + row["text"]],
                                       normalize_embeddings=True, show_progress_bar=False)[0]
            self.assertGreater(float(actual @ saved), 0.99999)
