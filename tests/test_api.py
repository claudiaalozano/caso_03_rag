"""Integración Flask con DuckDB real, sin conexiones externas ni costes de API."""
import json
import unittest
from unittest.mock import patch

from src import rag_documental as rag
from src.api import backend
from src.api.main import MAX_BODY, app

ASK = "/api/question"
APPROVED = '{"supported":true,"reason":"ok","corrected_answer":""}'
REFUSED = {"text": "No dispongo de evidencia suficiente para responder", "passages": []}


def document(name, text, page=None):
    return {"text": text + " " + "economic history " * 22, "rerank_score": 4,
            "metadata": {"document": name, "source": "IMF" if page else "English Wikipedia",
                         "document_type": "pdf" if page else "wikipedia",
                         "page": page, "document_path": r"C:\privado\prueba.txt",
                         "url": "" if page else "https://en.wikipedia.org/w/index.php?oldid=123"}}


class WebTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.claude = self.enterContext(patch.object(rag, "call_claude"))
        self.retrieve = self.enterContext(patch.object(rag, "retrieve_multi_query", return_value=[]))
        self.rank = self.enterContext(patch.object(rag, "rerank", side_effect=lambda q, items: items))

    def ask(self, question):
        response = self.client.post(ASK, json={"question": question})
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def test_assets_and_scope(self):
        self.assertEqual(self.client.get("/api/health").json["collection"], "economic_history_e5_v1")
        for path, mime in (("/", "text/html"), ("/bank.svg", "image/svg+xml"),
                           ("/css/styles.css", "text/css"), ("/js/app.js", "javascript")):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertIn(mime, response.content_type)
                self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
                self.assertNotIn(b"ANTHROPIC_API_KEY", response.data)
        with self.client.get("/vendor/economic-visuals.js") as response:
            self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/src/api/main.py").status_code, 404)
        self.assertEqual(self.client.get("/.env").status_code, 404)
        self.assertEqual(self.client.get("/", headers={"host": "example.org"}).status_code, 400)

    def test_limits(self):
        for question in ["", "  ", "x" * 1501, 123]:
            self.assertEqual(self.client.post(ASK, json={"question": question}).status_code, 422)
        self.assertEqual(self.client.post(ASK, data="text").status_code, 415)
        self.assertEqual(self.client.post(ASK, json={"question": "x"*MAX_BODY}).status_code, 413)
        self.assertEqual(self.client.post(ASK, json={"question": "PIB", "history":[]}).status_code, 422)
        self.claude.assert_not_called()

    def test_public_error(self):
        self.claude.side_effect = ValueError(r"C:\ruta\privada")
        response = self.client.post(ASK, json={"question": "PIB de España en 2020"})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("privada", response.text)

    def test_no_evidence_no_claude(self):
        for question in ("¿Qué tiempo hace hoy?", "PIB de Narnia en 2020",
                         "PIB de España en euros en 2020", "¿Qué fue Bretton Woods?",
                         "¿Cuál fue la deuda de España en 2020?"):
            self.assertEqual(self.ask(question), REFUSED)
        self.retrieve.return_value = [document("Informe", "World economy in 2020")]
        self.assertEqual(self.ask("Crisis de Narnia en 2020"), REFUSED)
        self.claude.assert_not_called()

    def test_numeric(self):
        answer = "El PIB fue de 1.289.783.836.971,21 USD corrientes en 2020 [F1]."
        self.claude.side_effect = [answer, APPROVED]
        data = self.ask("¿Cuál fue el PIB de España en 2020?")
        self.retrieve.assert_not_called()
        self.assertEqual(data["text"], answer)
        self.assertIn("World Bank", data["passages"][0]["text"])
        self.assertEqual(self.claude.call_count, 2)

    def test_latest_gdp_malaysia_spanish_name(self):
        from src.consultas_economicas import conectar, formatear_numero
        with conectar() as con:
            year, value = con.execute("""
                SELECT year, value FROM world_bank
                WHERE country_code = 'MYS' AND indicator_code = 'NY.GDP.MKTP.CD'
                  AND value IS NOT NULL ORDER BY year DESC LIMIT 1
            """).fetchone()
        self.claude.side_effect = [f'El PIB fue de {formatear_numero(value)} USD en {year} [F1].', APPROVED]
        data = self.ask('cual es el pib de malasia?')
        self.assertIn(f'{year}', data['text'])
        self.assertIn(formatear_numero(value), data['text'])
        self.assertIn('Malaysia (MYS)', data['passages'][0]['text'])
        self.assertIn('NY.GDP.MKTP.CD', data['passages'][0]['text'])
        self.retrieve.assert_not_called()

    def test_indicator(self):
        data = rag.get_numeric_evidence("¿Cuánto creció el PIB de España en 2020?")
        self.assertIn("NY.GDP.MKTP.KD.ZG", data)
        self.assertIn("-10,94", data)
        self.assertIsNone(rag.numeric_source("¿Cuánto creció el PIB de España en 2020?",
                                             rag.get_numeric_evidence("PIB de España en 2020")))

    def test_temporal_series_endpoint_returns_duckdb_data_and_calculations(self):
        response = self.client.post("/api/series", json={
            "source": "world_bank", "entity": "Spain",
            "indicator": "NY.GDP.MKTP.KD", "start_year": 2018, "end_year": 2022,
            "calculations": ["year_over_year", "cumulative_change", "cagr", "expansions_contractions", "summary_statistics", "before_after"],
            "event_year": 2020, "before_years": 2, "after_years": 2,
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual([row["year"] for row in data["observations"]], list(range(2018, 2023)))
        self.assertIn("NY.GDP.MKTP.KD", data["indicator"])
        self.assertIn("cagr", data["calculations"])
        self.assertIn("does not establish causality", data["calculations"]["before_after"]["interpretation"])
        self.claude.assert_not_called()

    def test_temporal_series_endpoint_rejects_invalid_or_unbounded_requests(self):
        for body in (
            {"source": "world_bank", "entity": "Spain", "indicator": "x", "start_year": 1800, "end_year": 2020, "unexpected": "x"},
            {"source": "world_bank", "entity": "Spain", "indicator": "x", "start_year": 2021, "end_year": 2020},
            {"source": "world_bank", "entities": ["Spain"], "indicator": "x", "start_year": 2000, "end_year": 2020},
        ):
            self.assertEqual(self.client.post("/api/series", json=body).status_code, 422)
        self.assertEqual(self.client.post("/api/series", data="{}", content_type="text/plain").status_code, 415)

    def test_visualization_endpoint_uses_real_series_and_keeps_gaps(self):
        response = self.client.post("/api/visualize", json={
            "question": "Muéstrame la evolución del PIB español entre 2019 y 2022"
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["chart_type"], "line")
        self.assertEqual(data["indicator"], "NY.GDP.MKTP.KD")
        self.assertEqual(data["years"], [2019, 2020, 2021, 2022])
        self.assertEqual(len(data["datasets"]), 1)
        self.assertEqual(len(data["datasets"][0]["data"]), 4)
        self.assertIn("no se interpolan", data["notes"][0])
        self.claude.assert_not_called()

    def test_visualization_endpoint_compares_countries(self):
        response = self.client.post("/api/visualize", json={
            "question": "Compara la evolución del PIB real de España y Alemania entre 2019 y 2022"
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["chart_type"], "line")
        self.assertEqual({row["label"] for row in data["datasets"]}, {"Spain", "Germany"})
        self.assertEqual(len(data["datasets"]), 2)
        self.claude.assert_not_called()

    def test_visualization_open_range_ends_at_last_stored_observation(self):
        response = self.client.post("/api/visualize", json={
            "question": "Muéstrame la evolución del PIB español desde 1980"
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["years"][0], 1980)
        self.assertGreater(data["years"][-1], 1990)
        self.assertEqual(len(data["years"]), len(data["datasets"][0]["data"]))
        self.claude.assert_not_called()

    def test_visualization_endpoint_rejects_unrecognized_intents_safely(self):
        for question in ("¿Qué fue la Gran Depresión?", "Grafica el PIB de España sin años", "Grafica productividad de España entre 2000 y 2020"):
            response = self.client.post("/api/visualize", json={"question": question})
            self.assertEqual(response.status_code, 422)
            self.assertNotIn("duckdb", response.text.casefold())
        self.claude.assert_not_called()

    def test_invented_number_or_citation(self):
        for text in ("El PIB fue 888 USD [F1].", "El PIB fue 1.289.783.836.971,21 [F2].",
                     "El PIB fue 1.289.783.836.971,21 [F1] [X8]."):
            self.claude.return_value = text
            self.assertEqual(self.ask("PIB de España en 2020"), REFUSED)

    def test_documentary(self):
        self.retrieve.return_value = [document("USA", "1929"), document("Great Depression", "Crisis of 1929")]
        self.claude.side_effect = ["La crisis empezó en 1929 [F2].", APPROVED]
        data = self.ask("¿Qué causó la Gran Depresión de 1929?")
        self.assertEqual([p["id"] for p in data["passages"]], ["F2"])
        self.assertIn("oldid=123", data["passages"][0]["sources"][0]["url"])
        self.assertIsNone(data["passages"][0]["sources"][0]["page"])
        self.assertNotIn("privado", str(self.claude.call_args_list))
        self.assertNotIn("privado", str(data))
        self.assertEqual(self.rank.call_count, 1)

    def test_mixed(self):
        self.retrieve.return_value = [document("Argentina.pdf", "Argentina inflation in 2022", 28)]
        q = "¿Cuál fue la inflación de Argentina en 2022 según el FMI y qué factores la explican?"
        self.claude.side_effect = ["En 2022, 72,431 % anual [F1]. Contexto [F2].", APPROVED]
        data = self.ask(q)
        self.assertIn("PCPIPCH", data["passages"][0]["text"])
        self.assertEqual(data["passages"][1]["sources"][0]["page"], 28)
        self.assertEqual(len(self.retrieve.call_args.args), 3)
        self.claude.side_effect = ["En 2022, 72,431 % anual [F1].", rag.REFUSAL]
        self.assertEqual(self.ask(q), REFUSED)

    def test_failed_verification(self):
        self.claude.side_effect = ["En 2020, 1.289.783.836.971,21 USD [F1].", "invalid"]
        result = self.client.post(ASK, json={"question": "PIB de España en 2020"})
        self.assertEqual(result.status_code, 503)
        self.assertNotIn(rag.REFUSAL, result.text)

    def test_partial(self):
        self.claude.side_effect = ["El PIB fue de 1.289.783.836.971,21 USD [F1].", APPROVED]
        result = self.ask("¿Cuál fue el PIB de España en 2020 y por qué cayó?")
        self.assertIn("Falta evidencia", result["text"])
        self.assertEqual(len(result["passages"]), 1)
        self.assertEqual(self.retrieve.call_count, 2)

    def test_signed_rate_and_verification(self):
        question = "¿Cuánto cayó el PIB de España en 2020?"
        self.claude.side_effect = ["El PIB cayó un **−10,94 %** en 2020 [F1].", APPROVED]
        result = self.ask(question)
        self.assertIn("variación del **−10,94 %**", result["text"])
        self.assertIn(result["text"], self.claude.call_args.args[1])
        self.claude.side_effect = ["El PIB creció un **10,94 %** en 2020 [F1]."]
        self.assertEqual(self.ask(question), REFUSED)

    def test_german_growth_combines_sources(self):
        question = "¿Cuánto creció el PIB alemán en 2015 y por qué?"
        self.retrieve.return_value = [document("Germany.pdf", "Germany 2015 exports", 19)]
        self.claude.side_effect = ["Creció un **1,66 %** [F1].\n\nContribuyeron las exportaciones [F2].", APPROVED]
        result = self.ask(question)
        self.assertEqual([p["id"] for p in result["passages"]], ["F1", "F2"])
        self.assertIn("Germany", result["passages"][0]["text"])
        self.assertIn(question, self.claude.call_args.args[1])

    def test_citation_scope(self):
        self.assertEqual(rag.prepare_draft("**Respuesta:**\n\nHubo stagflation [F2]."),
                         "Hubo estanflación [F2].")
        self.assertEqual(rag.prepare_draft("Una idea [F1]. Otra [F1]."), "Una idea. Otra [F1].")
        for draft in ["Una idea [F1]. Otra [F2].", "- Una [F1]\n- Otra [F1]",
                      "Un 5 % [F1]. Otra [F1].", "Una [F1].\n\nOtra [F1]."]:
            self.assertEqual(rag.prepare_draft(draft), draft)

    def test_structured_blocks_audited_with_original_ids(self):
        self.retrieve.return_value = [document("Informe A", "Crédito"), document("Informe B", "Bancos")]
        blocks = [{"texto": "La crisis se extendió.", "fuentes": ["F2", "F2"]},
                  {"texto": "**Crédito**. Se redujo.", "fuentes": ["F1"]},
                  {"texto": "Los bancos sufrieron pérdidas.", "fuentes": ["F2"]}]
        self.claude.side_effect = [json.dumps({"bloques":blocks, "lista":True}), APPROVED]
        result = self.ask("¿Qué efectos tuvo la crisis financiera?")
        self.assertIn("extendió [F2].\n\n- **Crédito**. Se redujo [F1].", result["text"])
        self.assertIn(result["text"], self.claude.call_args.args[1])
        self.assertEqual([p["id"] for p in result["passages"]], ["F1", "F2"])

    def test_bracketed_source_ids_still_require_audit(self):
        self.retrieve.return_value = [document("Informe A", "Crédito"), document("Informe B", "Bancos")]
        block = {"texto": "Se redujo el crédito.", "fuentes": [" [F2] ", "F2"]}
        self.claude.side_effect = [json.dumps({"bloques":[block]}), APPROVED]
        result = self.ask("¿Qué efectos tuvo la crisis financiera?")
        self.assertEqual(self.claude.call_count, 2)
        self.assertEqual(result["text"], "Se redujo el crédito [F2].")
        self.assertEqual([p["id"] for p in result["passages"]], ["F2"])

    def test_bracketed_sources_cannot_bypass_validation(self):
        self.retrieve.return_value = [document("Informe", "Crédito")]
        for label in ('[F2]', '[F1', '[[F1]]', '[F1, F2]', '[F0]'):
            self.claude.return_value = json.dumps({"bloques":[{"texto":"Frase", "fuentes":[label]}]})
            self.assertEqual(self.ask("¿Qué es el contagio financiero?"), REFUSED)

    def test_uncited_block_is_not_published_or_given_neighbor_citations(self):
        self.retrieve.return_value = [document("Informe A", "Crédito"), document("Informe B", "Bancos")]
        blocks = [{"texto": "No hay cifras.", "fuentes": []},
                  {"texto": "Se redujo el crédito.", "fuentes": ["F2"]},
                  {"texto": "Afirmación sin respaldo.", "fuentes": []}]
        self.claude.side_effect = [json.dumps({"bloques":blocks, "lista":True}), APPROVED]
        result = self.ask("¿Qué efectos tuvo la crisis financiera?")
        self.assertEqual(result["text"], "Se redujo el crédito [F2].")
        self.assertEqual([p["id"] for p in result["passages"]], ["F2"])
        self.assertEqual(self.claude.call_count, 2)
        self.assertNotIn("Afirmación sin respaldo", self.claude.call_args.args[1])

    def test_empty_sources_cannot_hide_a_conflicting_citation(self):
        self.retrieve.return_value = [document("Informe", "Crédito")]
        blocks = [{"texto":"Primera frase.", "fuentes":["F1"]},
                  {"texto":"Otra frase [F9].", "fuentes":[]}]
        self.claude.return_value = json.dumps({"bloques":blocks})
        self.assertEqual(self.ask("¿Qué efectos tuvo la crisis financiera?"), REFUSED)

    def test_structured_blocks_cannot_invent_sources(self):
        self.retrieve.return_value = [document("Informe", "Crédito")]
        for refs, text in [([], "Frase"), (["F2"], "Frase"), (["F1"], "Frase [F2]"),
                           (["F1"], "[F1]"), (["F1, F2"], "Frase")]:
            self.claude.return_value = json.dumps({"bloques":[{"texto":text,"fuentes":refs}]})
            self.assertEqual(self.ask("¿Qué es el contagio financiero?"), REFUSED)

    def test_long_correction_still_needs_approval(self):
        self.retrieve.return_value = [document("Informe", "Crédito")]
        rejected = json.dumps({"supported":False, "corrected_answer":"Algo " * 70 + "[F1]."})
        for verdict in [APPROVED, rejected]:
            self.claude.reset_mock()
            self.claude.side_effect = ["Borrador [F1].", rejected, "Menos crédito [F1].", verdict, "{}"]
            result = self.ask("¿Qué causó la crisis financiera?")
            self.assertIn("Menos crédito [F1].", self.claude.call_args_list[3].args[1])
            self.assertEqual(self.claude.call_count, 4 if verdict == APPROVED else 5)
            if verdict == APPROVED:
                self.assertEqual(result["text"], "Menos crédito [F1].")
            else:
                self.assertEqual(result, REFUSED)

    def test_section_requires_same_revision_and_unique_text(self):
        url = "https://en.wikipedia.org/w/index.php?oldid=123"
        article = { (url, "Test"): ("uno dos tres dos", [(0, 7, "Inicio"), (8, 16, "Fin")]) }
        with patch.object(backend, "_wiki_sections", return_value=article):
            self.assertEqual(backend.section_names(url, "Test", "uno  dos"), "Inicio")
            self.assertEqual(backend.section_names(url, "Test", "dos tres"), "Inicio · Fin")
            self.assertFalse(backend.section_names(url, "Test", "dos"))
            self.assertFalse(backend.section_names(url+"4", "Test", "uno"))
            self.assertFalse(backend.section_names(url, "Test", "ausente"))
