import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from src.ingestion import fuentes_catalogo as f


class CatalogTests(unittest.TestCase):
    def test_manual_pdf_registration_preserves_source_and_other_errors(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        work = root / 'experiment'
        self.enterContext(patch.multiple(f, ROOT=root, WORK=work))
        self.enterContext(redirect_stdout(io.StringIO()))
        row = dict(titulo='Informe', url='https://example.org/report.pdf', formato='pdf')
        source = root / 'fuentes.json'
        source.write_text(json.dumps({'documentos':{'pdf':{'enlaces':[row]}},'series':{}}),encoding='utf-8')
        path = root / 'manual.pdf'
        path.write_bytes(b'%PDF-1.7\nPDF de prueba')
        f.save(work/'errores.json', {row['url']:{}, 'https://other.org':{}})
        f.register_pdf(row['url'],path,source)
        saved = f.read(work/'descargas.json')[row['url']]
        self.assertEqual(saved['fuente'],dict(row,grupo='pdf',tipo='documentos'))
        self.assertEqual(saved['metodo'],'archivo_aportado_por_usuario')
        self.assertEqual((root/saved['archivo']).read_bytes(),path.read_bytes())
        self.assertEqual(list(f.read(work/'errores.json')),['https://other.org'])
        path.write_bytes(b'<html>Access denied</html>')
        with self.assertRaises(ValueError):
            f.register_pdf(row['url'],path,source)

    def test_validate_rejects_error_pages(self):
        for body, kind in [(b'<html>Access denied</html>', 'pdf'),
                           (b'{"error":"denied"}', 'json'),
                           (b'<html>error</html>', 'csv')]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                f.validate_body(body, kind)

    def test_wiki_keys_preserve_language(self):
        self.assertEqual(f.wikikey('https://en.wikipedia.org/wiki/Great_Depression'),
                         ('en', 'great depression'))
        self.assertNotEqual(f.wikikey('https://es.wikipedia.org/wiki/Great_Depression'),
                            f.wikikey('https://en.wikipedia.org/wiki/Great_Depression'))

    def test_zip_shared_url_downloaded_once_and_resumes(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        work = root / 'experiment'
        self.enterContext(patch.multiple(f, ROOT=root, WORK=work))
        self.enterContext(patch.object(f.time, 'sleep'))
        self.enterContext(redirect_stdout(io.StringIO()))
        source = root / 'fuentes.json'
        row = dict(titulo='Serie', url='https://api.worldbank.org/test', formato='csv')
        source.write_text(json.dumps({'documentos':{},'series':{'serie/banco_mundial':{
            'enlaces':[row, dict(row,titulo='Metadatos')]}}}),encoding='utf-8')
        raw = io.BytesIO()
        with zipfile.ZipFile(raw,'w') as archive:
            archive.writestr('../data.csv','year,value\n2020,1\n')
            archive.writestr('metadata.csv','code,name\nx,X\n')
        client = Mock()
        client.get.return_value.content = raw.getvalue()
        client.get.return_value.url = row['url']
        with patch.object(f,'session') as factory:
            factory.return_value.__enter__.return_value = client
            f.download(None,source)
            self.assertEqual(client.get.call_count,1)
            registry = f.read(work/'descargas.json')
            entry = next(iter(registry.values()))
            self.assertEqual(len(entry['miembros_csv']),2)
            for member in entry['miembros_csv']:
                self.assertTrue((root/member['archivo']).resolve().is_relative_to(work.resolve()))
            self.assertEqual([x['estado'] for x in f.plan(source)],['descargada','descargada'])
            f.download(None,source)
            self.assertEqual(client.get.call_count,1)
            (root/entry['archivo']).write_bytes(b'corrupto')
            self.assertEqual(f.plan(source)[0]['estado'],'pendiente')


if __name__ == '__main__':
    unittest.main()
