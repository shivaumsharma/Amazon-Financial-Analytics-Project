"""The quarterly files must agree with themselves and with the annual files."""
import pandas as pd
import pytest


def test_quarters_are_complete_and_in_order(amazon, later):
    labels = amazon["Quarter"].tolist() + later["Quarter"].tolist()
    expected = [f"{y}Q{q}" for y in range(2020, 2027) for q in range(1, 5)][:27]
    assert labels == expected


def test_segments_add_up(amazon):
    for metric, total in (("Revenue", "Total_Revenue"), ("Operating_Income", "Operating_Income")):
        parts = amazon[[f"North_America_{metric}", f"International_{metric}", f"AWS_{metric}"]].sum(axis=1)
        assert (parts == amazon[total]).all()


def test_product_lines_add_up_where_reported(amazon):
    lines = ["Online_Stores", "Physical_Stores", "Third_Party_Services", "Advertising", "Subscription", "Other", "AWS_Revenue"]
    known = amazon.dropna(subset=["Advertising"])
    assert len(known) == 18
    assert (known[lines].sum(axis=1) == known["Total_Revenue"]).all()


def test_only_early_2020_advertising_is_blank(amazon):
    assert amazon.loc[amazon["Advertising"].isna(), "Quarter"].tolist() == ["2020Q1", "2020Q2"]


@pytest.mark.parametrize("quarterly, yearly", [
    ("Total_Revenue", "Total_Revenue"), ("Operating_Income", "Operating_Income"), ("Net_Income", "Net_Income"),
    ("AWS_Revenue", "AWS_Revenue"), ("CFO", "CFO"), ("Capex", "Capex"),
])
def test_quarters_add_up_to_the_annual_sheet(amazon, annual, quarterly, yearly):
    sums = amazon.groupby("Year")[quarterly].sum() / 1000
    assert (sums - annual.set_index("Year")[yearly]).abs().max() < 0.006


def test_advertising_matches_the_annual_sheet(amazon, annual):
    sums = amazon[amazon["Year"] > 2020].groupby("Year")["Advertising"].sum() / 1000
    reported = annual.set_index("Year")["Advertising_Revenue"]
    assert (sums - reported.loc[2021:]).abs().max() < 0.006
    assert reported[2020] == 19.77


def test_indian_quarters_add_up_to_the_annual_file(indian, root):
    indian["FY"] = "FY20" + indian["Fiscal_Quarter"].str[-2:]
    sums = indian.groupby(["Company", "FY"])["Revenue_INR_Mn"].agg(["sum", "size"])
    yearly = pd.read_csv(root / "data" / "indian_market_comparison.csv").set_index(["Company", "Fiscal_Year"])
    full = sums[sums["size"] == 4]
    assert len(full) == 10  # Swiggy has no quarters before FY24
    for key, row in full.iterrows():
        assert row["sum"] / 10 == pytest.approx(yearly.loc[key, "Revenue_INR_Cr"], abs=1.5)


def test_every_row_has_a_documented_source(amazon, indian, root):
    text = (root / "data" / "SOURCES.md").read_text(encoding="utf-8")
    ids = {part.strip() for value in [*amazon["Source_ID"], *indian["Source_ID"]] for part in value.split(",")}
    assert all(f"| {source} |" in text for source in ids)
