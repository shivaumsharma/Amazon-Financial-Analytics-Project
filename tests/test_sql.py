"""Run the query files on SQLite and compare them with pandas. The files themselves target MySQL 8."""
import re
import sqlite3

import pandas as pd
import pytest

from build_quarterly_sql import build
from quarterly import FX_BY_FY, build_peer_quarters

QUERIES = ["01_quarter_over_quarter_growth", "02_rolling_four_quarters", "03_segment_mix", "04_company_ranking"]


def query_body(root, name):
    text = (root / "Sql" / "queries" / f"{name}.sql").read_text(encoding="utf-8")
    return "\n".join(line for line in text.splitlines() if not line.startswith(("--", "USE "))).strip()


@pytest.fixture
def run(root, indian):
    db = sqlite3.connect(":memory:")
    amazon = pd.read_csv(root / "data" / "amazon_quarterly.csv")
    indian["FX_INR_Per_USD"] = indian["Fiscal_Quarter"].str[-4:].map(FX_BY_FY)
    for name, table in (("amazon_quarterly", amazon), ("indian_quarterly", indian)):
        numbers = [c for c in table.select_dtypes("number") if c not in ("Year", "Qtr")]
        table.astype({c: float for c in numbers}).to_sql(name, db, index=False)
    yield lambda name: pd.read_sql(query_body(root, name), db)
    db.close()


def test_data_script_matches_the_csv_files(root):
    assert (root / "Sql" / "quarterly_data.sql").read_text(encoding="utf-8") == build()


def test_growth_query(run, amazon):
    result = run(QUERIES[0])
    pd.testing.assert_series_equal(result["QoQ_Growth_Pct"], amazon["Revenue_QoQ"], check_names=False, atol=0.051)
    pd.testing.assert_series_equal(result["YoY_Growth_Pct"], amazon["Revenue_YoY"], check_names=False, atol=0.051)


def test_rolling_query(run, amazon):
    result, full = run(QUERIES[1]).set_index("Quarter"), amazon.dropna(subset=["Revenue_TTM"]).set_index("Quarter")
    assert len(result) == 17
    pd.testing.assert_series_equal(result["Revenue_TTM"], full["Revenue_TTM"])
    pd.testing.assert_series_equal(result["Operating_Margin_TTM_Pct"], full["Operating_Margin_TTM"], check_names=False, atol=0.051)


def test_mix_query(run, amazon):
    result = run(QUERIES[2]).pivot(index="Quarter", columns="Segment", values="Share_Pct")
    known = amazon.dropna(subset=["Advertising"]).set_index("Quarter")
    for segment, column in (("AWS", "AWS_Revenue_Share"), ("Ads", "Advertising_Share"), ("Retail", "Retail_Revenue_Share")):
        pd.testing.assert_series_equal(result[segment], known[column], check_names=False, atol=0.051)


def test_ranking_query(run, amazon, indian):
    result = run(QUERIES[3])
    assert result["Quarter"].unique().tolist() == ["2024Q2", "2024Q3", "2024Q4"]
    peers = build_peer_quarters(amazon, indian).set_index(["Quarter", "Company"])
    for row in result.itertuples():
        assert row.YoY_Growth_Pct == pytest.approx(peers.loc[(row.Quarter, row.Company), "Revenue_YoY"], abs=0.051)
    last = result[result["Quarter"] == "2024Q4"].set_index("Company")
    assert last["Growth_Rank"].to_dict() == {"Zomato": 1, "Swiggy": 2, "Nykaa": 3, "Amazon": 4}
    assert last["Margin_Rank"].to_dict() == {"Amazon": 1, "Nykaa": 2, "Zomato": 3, "Swiggy": 4}


@pytest.mark.parametrize("name", QUERIES)
def test_readme_shows_the_current_query(root, name):
    assert query_body(root, name) in (root / "README.md").read_text(encoding="utf-8")


def test_annual_script_matches_the_workbook(root, annual):
    script = (root / "Sql" / "amazon_financial_analysis.sql").read_text(encoding="utf-8")
    for row in annual.itertuples(index=False):
        inserted = re.search(rf"\(({row.Year}\s*,[^)]*)\)", script).group(1)
        assert [float(v) for v in inserted.split(",")] == pytest.approx([float(v) for v in row])
