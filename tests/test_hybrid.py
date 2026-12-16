import json
import unittest
from unittest.mock import patch

from src import hybrid, rag_documental as r
from src.evaluation.compare_v1_v2 import production


class Fixture:
    id = 'in-memory'

    def count(self):
        return 3

    def get(self, **kwargs):
        return dict(ids=['s','l','shared'],
                    documents=['production and employment in a market economy',
                               'a historical study on industrial activity and commerce',
                               'employment in industry and trade after industrialization'],
                    metadatas=[{'document':'A'}, {'document':'B','section_title':'Productivity'},
                               {'document':'C'}])

    def query(self, **kwargs):
        return dict(ids=[['s','shared']], distances=[[.1,.2]])


class TestHybrid(unittest.TestCase):
    def test_review_scope(self):
        selected = [dict(metadata={'document':'Example'}, text=t) for t in ('unrelated','support')]
        with patch.object(r,'call_claude',return_value='{"supported":true}') as call:
            r._review_documentary_answer('q','Respuesta [F2].',selected)
            payload = call.call_args.args[1]
            self.assertIn('unrelated',payload)
            self.assertIn('PASAJES CITADOS',payload)
            self.assertIn('OTROS PASAJES RECUPERADOS',payload)
            self.assertIn('[F2]\\nArtículo'.replace('\\n','\n'),payload)

    def test_retry_preserves_first_pass(self):
        doc = dict(text='A relevant passage about employment in industry', metadata={'document':'Trade'},
                   rerank_score=-.1, ranks={'vector':1,'bm25':4})
        with patch.object(r,'retrieve_multi_query',side_effect=[[doc],[]]), patch.object(
                r,'rerank',side_effect=lambda q,c:c):
            self.assertEqual(r.collect_documents('Employment in industry'),[doc])

    def test_channels(self):
        class Model:
            def encode(self, inputs, normalize_embeddings):
                self.inputs = inputs
                return self

            def tolist(self):
                return [[1.]]

        model = Model()
        rows = hybrid.retrieve(Fixture(), model, ['productivity trade'], 3, 3)
        self.assertEqual(model.inputs, ['query: productivity trade'])
        self.assertEqual(rows[0]['id'], 'shared')
        self.assertEqual(set(x['id'] for x in rows), {'s','l','shared'})
        self.assertEqual(set(rows[0]['ranks']), {'vector','bm25'})

    def test_context(self):
        q = '¿Cómo evolucionó la moneda de Japón en 1980 y qué efectos tuvo?'
        self.assertIn(q, r.english_query(q))
        self.assertGreaterEqual(len(r.subqueries(q)), 2)
        self.assertIn('japan', r.english_query(q))
        self.assertEqual(production()['english_query'](q),r.english_query(q))
        self.assertIn('Prices',r.build_context([dict(metadata=dict(document='C',section_title='Prices'),text='x')]))

    def test_series(self):
        self.assertFalse(r.needs_series('¿Qué función tuvo el Fondo Monetario Internacional?'))
        self.assertFalse(r.needs_series('¿Cómo afectó la inflación a las familias en 1991?'))
        self.assertTrue(r.needs_series('¿Cuál fue la población en 1991?'))
        self.assertTrue(r.needs_series('¿Qué crecimiento prevé el FMI?'))
        self.assertFalse(r.needs_series('¿Por qué hubo desempleo en 1991?'))

    def test_recovery(self):
        doc = dict(text='A relevant passage about employment in industry', metadata={'document':'Trade'},
                   rerank_score=-.1, ranks={'vector':1,'bm25':4})
        with patch.object(r,'retrieve_multi_query',side_effect=[[],[doc]]) as search, \
                patch.object(r,'rerank',side_effect=lambda q,c:c):
            self.assertEqual(r.collect_documents('Employment in industry'),[doc])
            self.assertTrue(search.call_args.kwargs['retry'])

    def test_forecast(self):
        data = 'Indicador: GDP growth\n2025: 1,50 % (observado)\nFuente: Test'
        self.assertIsNone(r.numeric_source('Previsión de crecimiento del PIB en 2025',data))
        self.assertIsNone(r.numeric_source('PIB en 2025',data))
        self.assertIsNotNone(r.numeric_source('Crecimiento del PIB en 2025',data))
        self.assertIsNone(r.numeric_source('PIB per capita en 2025',data))
        self.assertIsNone(r.numeric_source('Crecimiento del PIB en 2024',data))

    def test_technical(self):
        with patch.object(r,'call_claude',return_value='{}'):
            with self.assertRaises(RuntimeError):
                r.verify_documentary_answer('q','a',[{'metadata':{},'text':'e'}])

    def test_literal_and_review_both_required(self):
        body = 'Industrial employment fell as the factories closed their doors'
        sources = [dict(metadata={'document':'Example'}, text=body)]
        for literal, approved in [(body,True),(body,False),(body+' yesterday',True)]:
            claim = dict(fuente='F1', literal=literal, respuesta='Se redujo el empleo industrial.')
            with patch.object(r,'call_claude',side_effect=[
                    json.dumps(claim), json.dumps({'supported':approved})]) as calls:
                answer, refs = r.recover_grounded_claim('¿Qué pasó con el empleo?',sources)
                self.assertEqual(bool(refs), approved and literal==body)
                self.assertEqual(calls.call_count, 2 if literal==body else 1)
