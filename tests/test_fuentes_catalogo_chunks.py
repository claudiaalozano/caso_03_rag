import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.chunking import create_fuentes_catalogo_chunks as chunks
from src.ingestion import fuentes_catalogo as catalog


class CatalogChunkTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(catalog,'ROOT',self.root))
        (self.root/'source').write_bytes(b'original')
        self.common=dict(document_id='doc',document='Documento',document_path='source',
                         content_sha256=catalog.digest(b'original'),source='Test')

    def test_section_reconstruction_overlap_hierarchy_and_shared_sources(self):
        text=' \n'+''.join(f'w{i}\n' for i in range(900))+' \n'
        section=dict(section_id='s0',section_index=0,section_title='Historia',section_level=2,
                     parent_section_id=None,raw_heading='== Historia ==\n',text=text)
        other=dict(section,section_id='s1',section_index=1,section_title='Industria',
                   section_level=3,parent_section_id='s0')
        doc=dict(self.common,document_type='wikipedia',sections=[section,other])
        pair=[(self.root/'doc.json',doc)]
        rows,report=chunks.build(pair,set())
        self.assertEqual(len(rows),2)
        self.assertEqual(report['source_occurrences'],4)
        self.assertEqual(report['overlaps_checked'],2)
        self.assertEqual(rows[0]['text'].split()[-90:],rows[1]['text'].split()[:90])
        self.assertEqual(rows[0]['additional_sources'][0]['section_path'],['Historia','Industria'])
        self.assertIsNone(rows[0]['page'])
        self.assertEqual((rows,report),chunks.build(pair,set()))

    def test_pdf_pages_and_excluded_graph_remain_distinct(self):
        doc=dict(self.common,document_type='pdf',pages=[
            dict(page=1,text='Primera página con información económica.'),
            dict(page=2,text='Gráfico difícil de extraer'),
            dict(page=3,text='Tercera página con información económica.')])
        rows,report=chunks.build([(self.root/'doc.json',doc)],{('source',2)})
        self.assertEqual([r['page'] for r in rows],[1,3])
        self.assertEqual(report['skipped'][0]['page'],2)
        self.assertTrue(all('Gráfico' not in row['text'] for row in rows))


if __name__ == '__main__':
    unittest.main()
