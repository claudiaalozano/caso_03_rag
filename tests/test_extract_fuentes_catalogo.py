import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf

from src.preprocessing import extract_fuentes_catalogo as f


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(f,'ROOT',self.root))

    def entry(self, filename, content, format, **meta):
        (self.root/filename).write_bytes(content)
        return dict(archivo=filename, sha256=hashlib.sha256(content).hexdigest(),formato=format,
                    fuente=dict(titulo='Documento',url='https://example.org/source',idioma='es'), **meta)

    def test_wiki_exact_reconstruction_and_language_ids(self):
        body='Introducción económica.\n\n== Historia ==\nTexto con ñ.\n=== Causas ===\nOtro párrafo.\n'
        entry=self.entry('texto.txt',body.encode(),'txt',language='es',page_id=1,
                         revision_id=2,permanent_url='https://es.wikipedia.org/w/index.php?oldid=2')
        doc=f.extract_record(entry)
        self.assertEqual(''.join(s['raw_heading']+s['text'] for s in doc['sections']),body)
        self.assertEqual(doc['sections'][-1]['section_level'],3)
        self.assertIsNone(doc['page'])
        other=f.extract_record(dict(entry,language='en'))
        self.assertNotEqual(doc['document_id'],other['document_id'])
        (self.root/'texto.txt').write_text('alterado',encoding='utf-8')
        with self.assertRaises(ValueError):
            f.extract_record(entry)

    def test_pdf_page_numbers_and_empty_page_warning(self):
        pdf=pymupdf.open()
        pdf.new_page().insert_text((60,60),'Economic history and trade')
        pdf.new_page()
        entry=self.entry('informe.pdf',pdf.tobytes(),'pdf')
        pdf.close()
        doc=f.extract_record(entry)
        self.assertEqual([p['page'] for p in doc['pages']],[1,2])
        self.assertIn('Economic history',doc['pages'][0]['text'])
        self.assertIn(2,doc['extraction_warnings'][0]['pages'])

    def test_html_main_paragraphs_and_hierarchy(self):
        body=b'<nav>Menu</nav><main><h1>Title</h1><p>First <strong>paragraph</strong>.</p><script>ignore()</script><h2>Trade</h2><p>Second paragraph.</p><table><tr><td>1930</td><td>100</td></tr></table></main><footer>Footer</footer>'
        entry=self.entry('ensayo.html',body,'html')
        doc=f.extract_record(entry)
        text=''.join(s['raw_heading']+s['text'] for s in doc['sections'])
        self.assertIn('First paragraph.',text)
        self.assertIn('1930\n\n100',text)
        self.assertNotIn('ignore',text)
        self.assertNotIn('Footer',text)
        self.assertEqual(doc['sections'][1]['parent_section_id'],doc['sections'][0]['section_id'])


if __name__ == '__main__':
    unittest.main()
