import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.embeddings import build_catalogo_e5 as b


class CollectionInputsTests(unittest.TestCase):
    def test_new_records_check_vector_hash_and_keep_nulls_in_manifest(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(b.additions,'OUT',root))
        chunks=root/'chunks.jsonl'
        chunks.write_text('fixture',encoding='utf-8')
        self.enterContext(patch.object(b.additions,'CHUNKS',chunks))
        source=dict(text='Original text',prefix='Document: Source. ',
                    metadata=dict(chunk_id='c',segment_index=0,document_type='html',page=None))
        self.enterContext(patch.object(b,'prepare',return_value=[source]))
        vector=np.full((1,384),1/np.sqrt(384),dtype=np.float32)
        np.save(root/'vectors_0000.npy',vector)
        row=dict(id='c_s0',metadata=source['metadata'],text=source['text'],
            segment_char_start=0,segment_char_end=len(source['text']),prefix='passage: '+source['prefix'],
            input_tokens=8,token_start=0,token_end=2,vector_file='vectors_0000.npy',vector_row=0,
            vector_sha256=b.base.digest(vector[0].tobytes()))
        manifest=root/'manifest.jsonl'
        manifest.write_text(json.dumps(row)+'\n',encoding='utf-8')
        b.catalog.save(root/'summary.json',dict(model=b.base.MODEL,revision=b.base.REVISION,
            dimension=384,normalized=True,unique_ids=1,input_sha256=b.base.digest(chunks.read_bytes()),
            manifest_sha256=b.base.digest(manifest.read_bytes())))
        result=list(b.new_records())
        self.assertEqual(result[0][0],'c_s0')
        self.assertNotIn('page',result[0][2])
        self.assertIsNone(json.loads(manifest.read_text())['metadata']['page'])
        vector[0,0]=float('inf')
        np.save(root/'vectors_0000.npy',vector)
        with self.assertRaises(ValueError):
            list(b.new_records())

    def test_combined_rejects_repeated_ids(self):
        row=('same','text',{},np.ones(384))
        with patch.object(b.rebuild,'records',return_value=iter([row])),patch.object(b,'new_records',return_value=iter([row])):
            with self.assertRaises(ValueError):
                list(b.combined())


if __name__=='__main__':
    unittest.main()
