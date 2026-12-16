import unittest

import duckdb

from src.temporal_analysis import (
    assert_comparable,
    cagr,
    classify_visualization_question,
    compare_periods,
    cumulative_change,
    expansions_contractions,
    find_metadata_discontinuities,
    latest_available_year,
    query_comparison,
    query_series,
    summary_statistics,
    year_over_year,
)


class TemporalAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.observations = [
            {"year": 2000, "value": 100.0, "unit": "index", "base": "2015", "source": "source-a", "data_status": "actual"},
            {"year": 2001, "value": 110.0, "unit": "index", "base": "2015", "source": "source-a", "data_status": "actual"},
            {"year": 2002, "value": 99.0, "unit": "index", "base": "2015", "source": "source-b", "data_status": "actual"},
            {"year": 2004, "value": 121.0, "unit": "index", "base": "2015", "source": "source-b", "data_status": "projection"},
        ]

    def test_query_series_uses_exact_selectors_and_reports_gaps(self):
        con = duckdb.connect(":memory:")
        con.execute("CREATE TABLE world_bank(country VARCHAR, indicator_code VARCHAR, indicator VARCHAR, value DOUBLE, year INTEGER, unit VARCHAR, source VARCHAR, base_year INTEGER, definition VARCHAR, license VARCHAR)")
        con.executemany("INSERT INTO world_bank VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            ("Spain", "GDP.REAL", "Real GDP", 100.0, 2000, "constant USD", "WB", 2015, "definition", "license"),
            ("Spain", "GDP.REAL", "Real GDP", 110.0, 2001, "constant USD", "WB", 2015, "definition", "license"),
            ("France", "GDP.REAL", "Real GDP", 200.0, 2000, "constant USD", "WB", 2015, "definition", "license"),
        ])
        result = query_series(con, source="world_bank", entity="Spain", indicator="GDP.REAL", start_year=2000, end_year=2002)
        self.assertEqual([r["year"] for r in result["observations"]], [2000, 2001])
        self.assertEqual(result["missing_years"], [2002])
        self.assertEqual(result["unit"], "constant USD")
        con.close()

    def test_imf_uses_indicator_code_and_preserves_scale_and_currency(self):
        con = duckdb.connect(":memory:")
        con.execute("CREATE TABLE imf(country VARCHAR, indicator_code VARCHAR, indicator VARCHAR, value DOUBLE, year INTEGER, unit VARCHAR, scale VARCHAR, currency VARCHAR, source VARCHAR, base_year VARCHAR, data_status VARCHAR, dataset VARCHAR, publication_date VARCHAR, projection_notes VARCHAR)")
        con.execute("INSERT INTO imf VALUES ('Spain', 'NGDP_RPCH', 'GDP growth', 2.5, 2020, 'percent', 'units', NULL, 'IMF', NULL, 'actual', 'WEO', '2026-10', NULL)")
        result = query_series(con, source="imf", entity="Spain", indicator="NGDP_RPCH", start_year=2020, end_year=2020)
        self.assertEqual(result["observations"][0]["indicator_name"], "GDP growth")
        self.assertEqual(result["observations"][0]["unit"], "percent | units")
        con.close()

    def test_un_population_requires_locid_and_preserves_variant_status(self):
        con = duckdb.connect(":memory:")
        con.execute("CREATE TABLE un_population(LocID INTEGER, Location VARCHAR, year INTEGER, Variant VARCHAR, TPopulation1July VARCHAR, data_status VARCHAR, source VARCHAR, dataset VARCHAR)")
        con.execute("CREATE TABLE un_population_indicators(indicator_code VARCHAR, indicator_name VARCHAR, unit VARCHAR)")
        con.executemany("INSERT INTO un_population VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
            (840, "United States", 2023, "Medium", "334914895", "estimate", "UN DESA", "WPP 2024"),
            (840, "United States", 2024, "Medium", "337470185", "projection", "UN DESA", "WPP 2024"),
            (840, "United States", 2024, "Low", "336000000", "projection", "UN DESA", "WPP 2024"),
        ])
        con.execute("INSERT INTO un_population_indicators VALUES ('TPopulation1July', 'Total population on 1 July', 'persons')")
        result = query_series(con, source="un_population", entity="LocID:840", indicator="TPopulation1July", start_year=2023, end_year=2024)
        self.assertEqual(len(result["observations"]), 2)
        self.assertEqual(result["entity_name"], "United States")
        self.assertEqual(result["observations"][0]["data_status"], "estimate")
        self.assertEqual(result["observations"][1]["data_status"], "projection")
        historical_only = query_series(con, source="un_population", entity="LocID:840", indicator="TPopulation1July", start_year=2023, end_year=2024, include_non_actual=False)
        self.assertEqual([row["year"] for row in historical_only["observations"]], [2023])
        with self.assertRaises(ValueError):
            query_series(con, source="un_population", entity="United States", indicator="TPopulation1July", start_year=2023, end_year=2024)
        con.close()

    def test_annual_growth_does_not_bridge_missing_year(self):
        rows = year_over_year(self.observations)
        self.assertEqual([row["year"] for row in rows], [2001, 2002])
        self.assertAlmostEqual(rows[0]["percent_change"], 10.0)
        self.assertAlmostEqual(rows[1]["percent_change"], -10.0)

    def test_cumulative_change_and_cagr(self):
        rows = [{"year": 2000, "value": 100}, {"year": 2002, "value": 121}]
        self.assertEqual(cumulative_change(rows)["absolute_change"], 21)
        self.assertAlmostEqual(cagr(rows), 10.0)

    def test_cagr_rejects_nonpositive_base(self):
        with self.assertRaises(ValueError):
            cagr([{"year": 2000, "value": 0}, {"year": 2001, "value": 5}])

    def test_expansions_contractions_and_missing_years(self):
        result = expansions_contractions(self.observations)
        self.assertEqual(result["expansion_years"], [2001])
        self.assertEqual(result["contraction_years"], [2002])
        self.assertNotIn(2004, result["expansion_years"])

    def test_growth_rate_series_classification_uses_rate_sign(self):
        rows = [{"year": 2020, "value": -3.2}, {"year": 2021, "value": 0.0}, {"year": 2022, "value": 2.4}]
        result = expansions_contractions(rows, values_are_growth_rates=True)
        self.assertEqual(result["contraction_years"], [2020])
        self.assertEqual(result["unchanged_years"], [2021])
        self.assertEqual(result["expansion_years"], [2022])

    def test_before_after_is_descriptive(self):
        rows = [{"year": y, "value": v} for y, v in [(1998, 2), (1999, 4), (2000, 6), (2001, 8)]]
        result = compare_periods(rows, event_year=2000, before_years=2, after_years=2)
        self.assertEqual(result["before"]["mean"], 3)
        self.assertEqual(result["after"]["mean"], 7)
        self.assertIn("does not establish causality", result["interpretation"])

    def test_summary_statistics(self):
        self.assertEqual(summary_statistics(self.observations)["median"], 105.0)
        self.assertEqual(summary_statistics([])["n"], 0)

    def test_metadata_discontinuity_detection(self):
        result = find_metadata_discontinuities(self.observations)
        self.assertEqual(result[0]["year"], 2002)
        self.assertIn("source", result[0]["metadata_changes"])

    def test_series_comparison_rejects_mixed_unit_or_basis(self):
        with self.assertRaises(ValueError):
            assert_comparable([{"unit": "current USD", "base": None}, {"unit": "constant USD", "base": 2015}])

    def test_query_comparison_requires_compatible_bases(self):
        con = duckdb.connect(":memory:")
        con.execute("CREATE TABLE world_bank(country VARCHAR, indicator_code VARCHAR, indicator VARCHAR, value DOUBLE, year INTEGER, unit VARCHAR, source VARCHAR, base_year INTEGER, definition VARCHAR, license VARCHAR)")
        con.executemany("INSERT INTO world_bank VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            ("Spain", "GDP.REAL", "Real GDP", 100.0, 2000, "constant USD", "WB", 2015, "definition", "license"),
            ("France", "GDP.REAL", "Real GDP", 200.0, 2000, "constant USD", "WB", 2010, "definition", "license"),
        ])
        with self.assertRaises(ValueError):
            query_comparison(con, source="world_bank", entities=["Spain", "France"], indicator="GDP.REAL", start_year=2000, end_year=2000)
        con.close()

    def test_chart_question_is_generalized_to_real_gdp_and_demonym(self):
        parsed = classify_visualization_question("Muéstrame la evolución del PIB español entre 1980 y 2025")
        self.assertEqual(parsed["source"], "world_bank")
        self.assertEqual(parsed["indicator"], "NY.GDP.MKTP.KD")
        self.assertEqual((parsed["start_year"], parsed["end_year"]), (1980, 2025))
        self.assertIsNone(classify_visualization_question("¿Qué fue la Gran Depresión?"))

    def test_chart_open_range_uses_latest_observed_year(self):
        parsed = classify_visualization_question("Muéstrame la evolución del PIB español desde 1980")
        self.assertEqual(parsed["start_year"], 1980)
        self.assertIsNone(parsed["end_year"])

        con = duckdb.connect(":memory:")
        con.execute("CREATE TABLE world_bank(country VARCHAR, indicator_code VARCHAR, value DOUBLE, year INTEGER, unit VARCHAR, source VARCHAR, base_year INTEGER, definition VARCHAR, license VARCHAR)")
        con.executemany("INSERT INTO world_bank VALUES ('Spain', 'GDP.REAL', ?, ?, 'constant USD', 'WB', 2015, '', '')", [(1.0, 2000), (2.0, 2003), (None, 2005)])
        self.assertEqual(latest_available_year(con, source="world_bank", entity="Spain", indicator="GDP.REAL"), 2003)
        con.close()


if __name__ == "__main__":
    unittest.main()
