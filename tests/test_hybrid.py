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
    def test_documentary_country_names_spanish_and_english(self):
        for country in ('Malasia', 'Malaysia'):
            self.assertIn('malaysia', r.english_query('Explica la economía de ' + country))
        self.assertIn('thailand', r.english_query('Explica la economía de Tailandia'))
        self.assertEqual(production()['english_query']('Economía de Malasia'),
                         r.english_query('Economía de Malasia'))

    def test_comparison_searches_both_referents(self):
        q = 'Compara las causas entre la Gran Depresión y la Gran Recesión'
        self.assertEqual(r.subqueries(q), ['la Gran Depresión', 'la Gran Recesión'])
        q = 'Contrasta el modelo de posguerra con el giro neoliberal y la globalización'
        self.assertEqual(r.subqueries(q), ['el modelo de posguerra', 'el giro neoliberal y la globalización'])
        self.assertEqual(r.subqueries('Explica la Gran Depresión'), [])

    def test_broad_impact_retrieval_keeps_question_and_country(self):
        q = '¿Cómo afectó la pandemia a EEUU?'
        expanded = r.english_query(q)
        self.assertIn('united states', expanded)
        self.assertIn(q, hybrid.broad_impact_query(q))
        self.assertIn('employment', hybrid.broad_impact_query(q))
        self.assertIsNone(hybrid.broad_impact_query('¿Qué tasa de inflación tuvo Francia en 1991?'))

    def test_soviet_aliases_are_search_terms_not_country_substitutions(self):
        for alias in ('URSS', 'URRS', 'Unión Soviética'):
            q = f'¿Qué coste tuvo el accidente de Chernóbil en la {alias}?'
            expanded = r.english_query(q)
            self.assertIn(q, expanded)
            self.assertIn('soviet union', expanded)
            self.assertIn('chernobyl', expanded)
            self.assertNotIn('russia', expanded)
        self.assertNotIn('soviet union', r.english_query('¿Qué pasó en Rusia?'))

    def test_documentary_expansion(self):
        question = '¿Cómo evolucionó la producción industrial japonesa en la posguerra?'
        query = r.english_query(question)
        self.assertIn(question, query)
        self.assertIn('japan', query)
        self.assertIn('manufacturing output', query)
        self.assertIn('postwar', query)
        self.assertIn('world war i wartime', r.english_query('Primera Guerra Mundial'))
        self.assertNotIn('world war ii', r.english_query('Primera Guerra Mundial'))
        self.assertEqual(production()['english_query'](question), query)

    def test_complementary_evidence_needs_direct_support(self):
        chosen = [dict(metadata={'document': 'A'}, text=t) for t in ('one', 'two')]
        evidence = dict(id='b', metadata={'document':'B', 'page':7},
                        text='In 1985 trade restrictions changed the market.',
                        ranks={'vector':3, 'bm25':12}, rerank_score=.6, rrf_score=.05)

        def find(rows, selected=chosen):
            return hybrid.complementary_source(rows, selected, 'trade restrictions 1985',
                                               ['1985'], 18)

        self.assertIs(find([evidence]), evidence)
        self.assertIsNone(find([evidence], []))
        self.assertIsNone(find([evidence], chosen[:1]))
        for change in (dict(ranks={'vector':1}), dict(rerank_score=-1),
                       dict(context_score=-5), dict(adjacent_to='other'),
                       dict(metadata={'document':'A'}), dict(text='In 1985 trade grew'),
                       dict(text='Trade restrictions in 1990')):
            with self.subTest(change=change):
                self.assertIsNone(find([dict(evidence, **change)]))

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
