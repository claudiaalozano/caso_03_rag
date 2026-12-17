import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from src import hybrid, rag_documental as rag
from src.ingestion import ampliar_historia as ingest
from src.embeddings import rebuild_chroma


class HistoryTests(unittest.TestCase):
    def test_country_names_spanish_english_and_nonoverlapping(self):
        from src.consultas_economicas import detectar_paises
        catalog = [('MYS','Malaysia'), ('THA','Thailand'), ('GIN','Guinea'),
                   ('GNQ','Equatorial Guinea'), ('PNG','Papua New Guinea'),
                   ('NZL','New Zealand'), ('ZAF','South Africa'), ('PYF','French Polynesia'),
                   ('TCA','Turks and Caicos Islands'), ('FRA','France'), ('TUR','Türkiye')]
        for name, code in [('Malasia','MYS'), ('Malaysia','MYS'),
                           ('Tailandia','THA'), ('Thailand','THA'),
                           ('Guinea Ecuatorial','GNQ'), ('Equatorial Guinea','GNQ'),
                           ('Papúa Nueva Guinea','PNG'), ('Nueva Zelanda','NZL'),
                           ('Sudáfrica','ZAF'), ('South Africa','ZAF'),
                           ('Polinesia Francesa','PYF'), ('Islas Turcas y Caicos','TCA')]:
            with self.subTest(name=name):
                self.assertEqual(detectar_paises('PIB de ' + name, catalog), [code])
        self.assertEqual(detectar_paises('PIB de Malasia y Tailandia', catalog), ['MYS','THA'])

    def test_indicator_word_is_not_always_a_series(self):
        for q in ('¿Qué banco de inversión quebró en 1991?',
                  '¿Cómo se llamó la política de deuda en 2001?',
                  '¿Qué fenómeno combinó inflación con desempleo en 1983?',
                  '¿Quién intervino en el mercado de deuda en 2010?'):
            with self.subTest(q=q):
                self.assertFalse(rag.needs_series(q))
        self.assertTrue(rag.needs_series('¿Qué tasa de inflación tuvo Francia en 1991?'))
        self.assertTrue(rag.needs_series('¿Cuál fue la deuda de Francia en 2001?'))

    def test_enumerations_preserve_original_and_ignore_short_clauses(self):
        q = '¿Cómo evolucionaron la industria, la inversión extranjera, el empleo y los salarios en Francia desde el final de la guerra?'
        self.assertIn('la inversión extranjera', hybrid.enumeration_queries(q))
        self.assertIn(q, rag.english_query(q))
        self.assertEqual(hybrid.enumeration_queries('En 1980, en Francia, ¿qué sucedió?'), [])
        self.assertIn('la inversión extranjera', hybrid.missing_topics(q, [{'text':'industry'}]))
        self.assertNotIn('la inversión extranjera', hybrid.missing_topics(q, [{'text':'investment'}]))
        self.assertEqual(hybrid.missing_topics(q, []), [])

    def test_isolated_download_rejects_redirects_preserves_revision_and_pages(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        work = root / 'data/experiments/historia'
        data = root / 'data/processed'
        self.enterContext(patch.multiple(ingest, ROOT=root, WORK=work, DATA=data,
                                         TOPICS={'demo':['Alias','Unique']}))
        self.enterContext(patch.object(rebuild_chroma,'INPUTS',{}))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(ingest.time,'sleep'))
        ingest.save(root / ingest.extraction.INDEX, {'Original':dict(title='Original',page_id=9)})
        body = 'History and trade. ' * 60 + '\n== Industry ==\n' + 'Industrial activity. ' * 70
        article = dict(title='Unique', page_id=10, revision_id=200, language='en',
                       permanent_url='https://en.wikipedia.org/w/index.php?oldid=200',
                       text=body, content_sha256=ingest.signature(body.encode()))
        with patch.object(ingest,'fetch',side_effect=[dict(article,page_id=9),article]):
            ingest.download()
        ingest.process()
        rows = [json.loads(line) for line in (data/'chunks'/ingest.ADDITIONS).read_text(
            encoding='utf-8').splitlines()]
        self.assertEqual(len(rows),2)
        self.assertTrue(all(str(row['page_id'])=='10' and row['revision_id']==200
                            and row['page'] is None for row in rows))
        self.assertEqual(rows[1]['section_title'], 'Industry')
        self.assertTrue((root/rows[1]['json_path']).is_file())
        raw = root / rows[0]['document_path']
        self.assertEqual(raw.read_text(encoding='utf-8'),body)
        raw.write_text('modificado',encoding='utf-8')
        with self.assertRaises(ValueError):
            ingest.verify_files()
        self.assertEqual(len(ingest.read(root/ingest.extraction.INDEX)),1)
