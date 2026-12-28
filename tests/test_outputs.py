"""Checks on the Excel model, the Power BI tables and the README."""
import re
import zipfile

import openpyxl
import pandas as pd
import pytest

from build_excel_model import build
from export_powerbi_tables import build_tables


@pytest.fixture(scope="module")
def model_path(root):
    return root / "excel" / "amazon_projection_model.xlsx"


def formulas(path):
    book = openpyxl.load_workbook(path)
    return {(ws.title, cell.coordinate): cell.value for ws in book for row in ws.iter_rows() for cell in row
            if isinstance(cell.value, str) and cell.value.startswith("=")}


def test_excel_results_are_formulas_without_errors(model_path):
    values = openpyxl.load_workbook(model_path, data_only=True)
    cells = formulas(model_path)
    assert len(cells) > 200
    for (sheet, cell) in cells:
        value = values[sheet][cell].value
        assert value is not None and not str(value).startswith("#"), (sheet, cell)
    assert [values["Check vs 2025"][f"B{r}"].value for r in (24, 25, 26)] == ["OK"] * 3


def test_excel_file_matches_its_script(model_path, tmp_path):
    build(tmp_path / "model.xlsx")
    assert formulas(tmp_path / "model.xlsx") == formulas(model_path)


def test_excel_projection_recomputed_in_python(model_path, amazon):
    yearly = amazon.groupby("Year").sum(numeric_only=True)
    revenue = profit = 0
    for segment in ("North_America", "International", "AWS"):
        sales, income = yearly[f"{segment}_Revenue"], yearly[f"{segment}_Operating_Income"]
        growth = (sales[2024] / sales[2022]) ** 0.5
        revenue += sales[2024] * growth**3
        profit += sales[2024] * growth**3 * income[2024] / sales[2024]
    sheet = openpyxl.load_workbook(model_path, data_only=True)["Projection"]
    assert sheet["E8"].value == pytest.approx(revenue)
    assert sheet["E14"].value == pytest.approx(profit)


def test_excel_file_has_no_personal_details(model_path):
    with zipfile.ZipFile(model_path) as archive:
        text = b"".join(archive.read(name) for name in archive.namelist())
    assert b"absPath" not in text and not re.search(rb"[\w.]+@[\w.]+\.com", text)


def test_powerbi_tables_are_current(root):
    for name, table in build_tables().items():
        saved = pd.read_csv(root / "Powerbi" / "tables" / f"{name}.csv")
        assert saved.columns.tolist() == table.columns.tolist() and len(saved) == len(table)
        numbers = table.select_dtypes("number").columns
        pd.testing.assert_frame_equal(saved[numbers], table[numbers].reset_index(drop=True), check_dtype=False, atol=1e-4)


def test_powerbi_quarters_all_exist_in_the_date_table():
    tables = build_tables()
    known = set(tables["dim_quarter"]["Quarter"])
    assert tables["dim_quarter"]["Quarter_Index"].diff().dropna().eq(1).all()
    for name in ("amazon_quarterly", "company_quarterly", "segment_mix", "forecast_check", "anomalies"):
        assert set(tables[name]["Quarter"]) <= known


def test_readme_prose_has_no_dashes_and_no_broken_links(root):
    text = (root / "README.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```|`[^`]*`|\]\([^)]*\)|<[^>]+>|^\|[ :|-]+\|$", "", text, flags=re.S | re.M)
    assert not re.search(r"[–—]|-", prose)
    for link in re.findall(r"\]\((?!http|#)([^)]+)\)", text):
        assert (root / link).exists(), link
