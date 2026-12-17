import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.embeddings import generate_catalogo_qwen3 as q
from src.ingestion import fuentes_catalogo as c


class CatalogEmbeddingTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path=self.root/'documentos.jsonl'
        self.enterContext(patch.object(q,'OUTPUT',self.path))
        self.enterContext(patch.object(q,'OUT',self.root))
        self.enterContext(patch.object(c,'ROOT',self.root))

    def inputs(self):
        rows=[]
        for i,kind in enumerate(('pdf','html','wikipedia')):
            rows.append(dict(chunk_id=f'c{i}',text=f'Texto original {i}',document='Informe',
                document_type=kind,page=7 if kind=='pdf' else None,section_path=['Historia'],
                source='Fuente',additional_sources=[],page_id=1 if kind=='wikipedia' else None,
                revision_id=2 if kind=='wikipedia' else None,
                permanent_url='https://en.wikipedia.org/w/index.php?oldid=2' if kind=='wikipedia' else None))
        self.path.write_text('\n'.join(json.dumps(r) for r in rows),encoding='utf-8')
        original=self.root/'documento.json'
        original.write_text('{"text":"Original"}',encoding='utf-8')
        c.save(self.path.with_name('resumen.json'),dict(output_sha256=c.digest(self.path.read_bytes()),
            input_sha256={'documento.json':c.digest(original.read_bytes())},unique_chunks=3))
        return q.prepare()

    def test_metadata_and_context_preserve_real_pages(self):
        rows=self.inputs()
        self.assertIn('Page: 7.',rows[0]['prefix'])
        self.assertNotIn('Page:',rows[1]['prefix'])
        self.assertNotIn('passage:',rows[0]['prefix'])
        self.assertIsNone(rows[2]['metadata']['page'])
        self.assertEqual(rows[1]['metadata']['chunk_id'],'c1')

    def test_validation_detects_vector_corruption(self):
        rows=self.inputs()
        vector=np.ones((3,1024),dtype=np.float32)/32
        np.save(self.root/'vectors.npy',vector)
        manifest=[]
        for i,row in enumerate(rows):
            manifest.append(dict(id=row['id'],text=row['text'],metadata=row['metadata'],
                input_text=row['prefix']+row['text'],vector_file='vectors.npy',vector_row=i,
                vector_sha256=c.digest(vector[i].tobytes())))
        path=self.root/'manifest.jsonl'
        path.write_text('\n'.join(json.dumps(r) for r in manifest),encoding='utf-8')
        c.save(self.root/'summary.json',dict(model=q.qwen.MODEL,dimension=1024,count=3,
                                            manifest_sha256=c.digest(path.read_bytes())))
        q.validate(rows)
        vector[1,0]=float('nan')
        np.save(self.root/'vectors.npy',vector)
        with self.assertRaises(ValueError):
            q.validate(rows)


if __name__=='__main__':
    unittest.main()
