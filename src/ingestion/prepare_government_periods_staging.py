"""Validate and stage the CPDS government-composition workbook separately."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data/raw/staging/cpds/government_composition_1960-2024_2026.xlsx"
OUT = ROOT / "data/processed/staging/cpds"
DB = ROOT / "databases/relational/government_periods_staging.duckdb"
SOURCE_URL = "https://cpds-data.org/wp-content/uploads/2026/11/government_composition_1960-2024_2026.xlsx"
LANDING_URL = "https://cpds-data.org/data/"


def scalar(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.date().isoformat() if not pd.isna(value) else None
    if hasattr(value, "item"):
        value = value.item()
    return value


def workbook_rows() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not INPUT.is_file():
        raise FileNotFoundError(INPUT)
    workbook = pd.ExcelFile(INPUT)
    rows: list[dict[str, Any]] = []
    invalid_rows = []
    summary_rows = 0
    non_government_rows = 0
    for country in workbook.sheet_names:
        sheet = pd.read_excel(INPUT, sheet_name=country, header=None)
        current_government = None
        current_investiture = None
        for offset, values in enumerate(sheet.iloc[5:].itertuples(index=False, name=None), start=6):
            year, investiture, government, *_rest = values
            days = values[4] if len(values) > 4 else None
            termination = values[5] if len(values) > 5 else None
            year_value, days_value = scalar(year), scalar(days)
            government_value = scalar(government)
            investiture_value = scalar(investiture)
            if isinstance(government_value, str) and government_value.strip():
                if government_value != current_government:
                    current_government = government_value.strip()
                    current_investiture = investiture_value
                elif investiture_value:
                    current_investiture = investiture_value
            if year_value is None and government_value is None and days_value is None:
                continue
            if str(year_value).casefold() == "year" or str(days_value).casefold() == "total":
                summary_rows += 1
                continue
            if not isinstance(government_value, str) or not government_value.strip():
                # The workbook includes additional annual summary tables below
                # the government-composition table. Do not misread ideology
                # percentages there as cabinet names.
                non_government_rows += 1
                continue
            if year_value is not None and (not isinstance(year_value, (int, float)) or not 1900 <= int(year_value) <= 2100):
                invalid_rows.append({"sheet": country, "row": offset, "year": str(year_value), "days": str(days_value)})
                continue
            if days_value is not None and (not isinstance(days_value, (int, float)) or not 0 <= float(days_value) <= 366):
                invalid_rows.append({"sheet": country, "row": offset, "year": str(year_value), "days": str(days_value)})
                continue
            if year_value is None and days_value is None and not government_value:
                continue
            rows.append({
                "country": country,
                "year": int(year_value) if year_value is not None else None,
                "government": str(government_value).strip() if government_value else None,
                "investiture_date": current_investiture,
                "days_in_year": int(days_value) if days_value is not None else None,
                "row_status": "complete" if year_value is not None and days_value is not None else "missing_year" if year_value is None else "missing_days",
                "termination_of_previous_government": scalar(termination),
                "source_row": offset + 1,
                "source_dataset": "CPDS Government Composition 1960-2024 (2026 release)",
                "source_url": LANDING_URL,
                "source_file_url": SOURCE_URL,
            })
    return rows, {"sheets": len(workbook.sheet_names), "sheet_names": workbook.sheet_names,
                  "summary_rows": summary_rows, "non_government_rows": non_government_rows,
                  "invalid_rows": invalid_rows}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, workbook_info = workbook_rows()
    input_hash = hashlib.sha256(INPUT.read_bytes()).hexdigest()
    keys = [(row["country"], row["year"], row["government"], row["days_in_year"]) for row in rows]
    duplicate_groups = len(keys) - len(set(keys))
    output_jsonl = OUT / "government_years.jsonl"
    with output_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    con = duckdb.connect(str(DB))
    try:
        con.execute("CREATE OR REPLACE TABLE government_years AS SELECT * FROM read_json_auto(?)", [str(output_jsonl)])
        db_count = con.execute("SELECT COUNT(*) FROM government_years").fetchone()[0]
        country_count = con.execute("SELECT COUNT(DISTINCT country) FROM government_years").fetchone()[0]
        year_range = con.execute("SELECT MIN(year), MAX(year) FROM government_years").fetchone()
    finally:
        con.close()
    manifest = {
        "dataset": "Supplement to the Comparative Political Data Set – Government Composition 1960-2024",
        "version": "2026-11-29",
        "authors": ["Klaus Armingeon", "Sarah Engler", "Lucas Leemann", "David Weisstanner"],
        "institutional_affiliations": ["University of Zurich", "Leuphana University Lueneburg", "University of Lucerne"],
        "landing_url": LANDING_URL,
        "file_url": SOURCE_URL,
        "license": "No license found on the dataset landing page; retain attribution and verify reuse terms before redistribution.",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_file": INPUT.relative_to(ROOT).as_posix(),
        "input_sha256": input_hash,
        "processed_file": output_jsonl.relative_to(ROOT).as_posix(),
        "database": DB.relative_to(ROOT).as_posix(),
        "records": len(rows),
        "database_records": db_count,
        "complete_records": sum(row["row_status"] == "complete" for row in rows),
        "incomplete_records_preserved": sum(row["row_status"] != "complete" for row in rows),
        "summary_rows_skipped": workbook_info["summary_rows"],
        "non_government_rows_skipped": workbook_info["non_government_rows"],
        "countries": country_count,
        "year_range": list(year_range),
        "duplicate_key_rows_preserved": duplicate_groups,
        "invalid_rows_skipped": len(workbook_info["invalid_rows"]),
        "invalid_row_examples": workbook_info["invalid_rows"][:20],
        "sheets": workbook_info["sheets"],
        "sheet_names": workbook_info["sheet_names"],
        "method_note": "Rows are retained at workbook row granularity; calendar-year days are descriptive exposure and do not establish policy causation.",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in (
        "records", "database_records", "complete_records", "incomplete_records_preserved", "summary_rows_skipped",
        "non_government_rows_skipped", "countries", "year_range", "duplicate_key_rows_preserved", "invalid_rows_skipped", "input_sha256"
    )}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
