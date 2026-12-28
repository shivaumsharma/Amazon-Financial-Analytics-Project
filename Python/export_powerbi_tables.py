"""Write the tables for the Power BI report to Powerbi/tables/."""
from pathlib import Path

import pandas as pd

from customer_analysis import ALL_ORDERS, NEAR_PROMISE, compare_delivery, load_customer_tables
from quarterly import (
    add_quarterly_metrics, build_peer_quarters, compare_models, detect_quarterly_anomalies, load_quarterly,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR, OUT_DIR = BASE_DIR / "data", BASE_DIR / "Powerbi" / "tables"
SEGMENTS = {"AWS": "AWS_Revenue", "Ads": "Advertising", "Retail": "Retail_Revenue"}


def build_tables():
    amazon = add_quarterly_metrics(load_quarterly(DATA_DIR / "amazon_quarterly.csv"))
    later = load_quarterly(DATA_DIR / "amazon_quarterly_holdout.csv")
    indian = load_quarterly(DATA_DIR / "indian_quarterly.csv")
    olist = load_customer_tables(DATA_DIR / "olist")

    dates = pd.concat([amazon, later, indian.rename(columns={"Calendar_Quarter": "Quarter"})])
    dates = dates[["Quarter", "Year", "Qtr", "Period_End"]].drop_duplicates("Quarter").sort_values("Quarter")
    dates["Quarter_Index"] = dates["Year"] * 4 + dates["Qtr"]

    peers = build_peer_quarters(amazon, indian)[["Company", "Quarter", "Revenue_USD_Mn", "Net_Income_USD_Mn", "Revenue_YoY"]]
    peers = peers.rename(columns={"Revenue_YoY": "Growth_YoY_Pct"})

    segments = pd.concat([
        amazon[["Quarter", column]].rename(columns={column: "Revenue_USD_Mn"}).assign(Segment=name)
        for name, column in SEGMENTS.items()
    ]).dropna()

    scores, paths = compare_models(amazon["Total_Revenue"], later["Total_Revenue"])
    forecast = later[["Quarter"]].assign(
        Reported_USD_Mn=later["Total_Revenue"], Forecast_USD_Mn=paths[scores["Model"].iloc[0]])

    anomalies = pd.concat([
        result[["Quarter", "Value", "Robust_Z", "Is_Anomaly", "Note"]].assign(Metric=metric)
        for metric, result in detect_quarterly_anomalies(amazon).items()
    ])

    tests = []
    for window in (NEAR_PROMISE, ALL_ORDERS):
        for outcome, label in (("repeat_90d", "Ordered again in 90 days"), ("low_review", "Review of 1 or 2 stars")):
            result = compare_delivery(olist["late_delivery_groups"], window, outcome)
            tests.append({
                "Window": window, "Outcome": label, "On_Time_Pct": result["rate_a"] * 100, "Late_Pct": result["rate_b"] * 100,
                "Difference_Pts": result["diff"] * 100, "CI_Low_Pts": result["ci_low"] * 100,
                "CI_High_Pts": result["ci_high"] * 100, "P_Value": result["p_value"]})

    amazon_columns = ["Quarter", "Total_Revenue", "Operating_Income", "Net_Income", "AWS_Revenue", "AWS_Operating_Income", "CFO", "Capex"]
    return {
        "dim_quarter": dates, "amazon_quarterly": amazon[amazon_columns], "company_quarterly": peers,
        "segment_mix": segments[["Quarter", "Segment", "Revenue_USD_Mn"]], "forecast_check": forecast, "anomalies": anomalies,
        "cohort_retention": olist["cohort_retention"], "repeat_summary": olist["repeat_summary"],
        "delivery_test": pd.DataFrame(tests), "reviews_by_day": olist["reviews_by_day"],
    }


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in build_tables().items():
        table.round(4).to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name}: {len(table)} rows")
