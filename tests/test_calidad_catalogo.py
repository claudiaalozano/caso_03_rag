"""Trazas de calidad por Flask, sin modelos locales ni API externa."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.evaluation import calidad_catalogo as audit


class QualityAuditTests(unittest.TestCase):
    def setUp(self):
        self.sdk = Mock(return_value=SimpleNamespace(
            content=[SimpleNamespace(type='text', text='Una explicación respaldada [F1].')],
            stop_reason='end_turn', usage=SimpleNamespace(input_tokens=42, output_tokens=9)))
        self.provider = SimpleNamespace(messages=SimpleNamespace(create=self.sdk))
        self.enterContext(patch.object(audit.rag, 'get_claude_client', return_value=self.provider))
        self.doc = dict(id='original_s0', text='A documented economic explanation.',
                        metadata=dict(document='Artículo', document_type='wikipedia', page=None,
                                      source='English Wikipedia', section_title='History',
                                      url='https://en.wikipedia.org/wiki/Example'))
        self.enterContext(patch.object(audit.rag, 'get_numeric_evidence', return_value='Dato de prueba'))

        def generate(question, selected):
            return audit.rag.call_claude('prompt', question), {'F1'}

        self.enterContext(patch.object(audit.rag, 'generate_answer', side_effect=generate))
        self.enterContext(patch.object(audit.rag, '_review_documentary_answer', return_value={'supported': True}))

        def ask(question):
            audit.rag.get_numeric_evidence(question)
            text, cited = audit.rag.generate_answer(question, [self.doc])
            audit.rag._review_documentary_answer(question, text, [self.doc])
            return text, [self.doc], cited

        self.enterContext(patch.object(audit.rag, 'ask_rag', side_effect=ask))

    def test_records_real_endpoint_sources_context_verification_and_usage(self):
        with audit.app.test_client() as client:
            row = audit.measure(client, audit.CASES[0])
        self.assertEqual(row['outcome'], 'respuesta_emitida')
        self.assertEqual(row['result']['passages'][0]['sources'][0]['section'], 'History')
        context = next(e['context'] for e in row['stages'] if e['stage'] == 'generate_answer')
        self.assertEqual(context[0]['id'], 'original_s0')
        self.assertIsNone(context[0]['metadata']['page'])
        review = next(e for e in row['stages'] if e['stage'] == '_review_documentary_answer')
        self.assertTrue(review['result']['supported'])
        self.assertEqual(row['api_calls'][0]['stage'], 'generate_answer')
        self.assertEqual(row['tokens']['input_tokens'], 42)
        self.assertEqual(row['tokens']['output_tokens'], 9)
        self.assertEqual(row['classification'], 'pendiente_revision_manual')
        # La instrumentación devuelve intactos los resultados del SDK y de Flask.
        self.assertEqual(row['result']['text'], 'Una explicación respaldada [F1].')
        json.dumps(row, default=audit.json_default)

    def test_503_is_technical_error_with_original_exception_recorded(self):
        self.sdk.side_effect = TimeoutError('No publicar este detalle')
        with audit.app.test_client() as client:
            row = audit.measure(client, audit.CASES[0])
        self.assertEqual(row['http_status'], 503)
        self.assertEqual(row['outcome'], 'error_tecnico')
        self.assertEqual(row['api_calls'][0]['error_type'], 'TimeoutError')
        self.assertNotIn('No publicar este detalle', json.dumps(row))

    def test_negative_control_makes_no_api_call(self):
        with (patch.object(audit.rag, 'ask_rag', return_value=(audit.rag.REFUSAL, [], set())),
              audit.app.test_client() as client):
            row = audit.measure(client, audit.CASES[-1])
        self.assertEqual(row['outcome'], 'rechazo')
        self.assertEqual(row['api_calls'], [])
        self.sdk.assert_not_called()

    def test_report_does_not_confuse_emission_with_accuracy(self):
        with audit.app.test_client() as client:
            row = audit.measure(client, audit.CASES[0])
        with tempfile.TemporaryDirectory() as tmp:
            summary = audit.write_report(Path(tmp), [row], dict(collection='experimental'))
            self.assertEqual(summary['outcomes']['respuesta_emitida'], 1)
            self.assertIn('Pendiente', summary['quality'])
            self.assertNotIn('accuracy', summary)
            self.assertIn('Artículo', (Path(tmp) / 'informe.md').read_text(encoding='utf-8'))

    def test_plan_never_loads_models_or_calls_provider(self):
        with (patch('sys.argv', ['calidad_catalogo']),
              patch.object(audit, 'select_build') as loader):
            audit.main()
        loader.assert_not_called()
        self.sdk.assert_not_called()


if __name__ == '__main__':
    unittest.main()
