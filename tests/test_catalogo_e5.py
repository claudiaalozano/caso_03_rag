import io
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.embeddings import generate_catalogo_e5 as e


class WordTokenizer:
    def encode(self,text,**kwargs):
        return list(range(len(text.split())+2))

    def __call__(self,text,**kwargs):
        return {'offset_mapping':[m.span() for m in re.finditer(r'\S+',text)]}


class CatalogE5Tests(unittest.TestCase):
    def test_segmentation_preserves_text_and_metadata_and_checks_vectors(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(e,'OUT',root))
        source=root/'chunks.jsonl'
        source.write_text('fixture',encoding='utf-8')
        self.enterContext(patch.object(e,'CHUNKS',source))
        self.enterContext(patch.object(e.catalog,'ROOT',root))
        text=' \n'+''.join(f'palabra{i}\n' for i in range(1100))+'  '
        chunks=[dict(text=text,prefix='Document: Informe. ',metadata=dict(
            chunk_id='c0',original_chunk_id='c0',document_type='html',page=None,
            section_title='Historia',segment_index=0))]
        base=e.load_base()
        tokenizer=WordTokenizer()
        rows=list(e.segment_records(base,tokenizer,chunks))
        self.assertGreater(len(rows),1)
        rebuilt=''
        for i,row in enumerate(rows):
            a,b=row['segment_char_start'],row['segment_char_end']
            self.assertEqual(row['text'],text[a:b])
            self.assertTrue(row['prefix'].startswith('passage: '))
            self.assertIsNone(row['metadata']['page'])
            self.assertLessEqual(row['input_tokens'],512)
            if i:self.assertEqual(rows[i-1]['token_end']-row['token_start'],60)
            rebuilt+=row['text'][len(rebuilt)-a:]
        self.assertEqual(rebuilt,text)

        class FakeModel:
            def encode(self,inputs,**kwargs):
                return np.full((len(inputs),384),1/np.sqrt(384),dtype=np.float32)

        base.OUT=root
        base.records=lambda t:e.segment_records(base,t,chunks)
        model=FakeModel()
        model.tokenizer=tokenizer
        base.generate(model)
        e.validate(base,chunks,tokenizer)
        path=root/'vectors_0000.npy'
        vectors=np.load(path)
        vectors[0,0]=float('nan')
        np.save(path,vectors)
        with self.assertRaises(ValueError):
            e.validate(base,chunks,tokenizer)


if __name__=='__main__':
    unittest.main()
