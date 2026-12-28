"""Quarterly metrics, anomaly detection and forecasting. Amazon figures are USD millions."""
from itertools import product

import numpy as np
import pandas as pd

ROBUST_THRESHOLD = 3.5  # Iglewicz and Hoaglin (1993) cut-off for the modified z-score
SEASON = 4

# Average INR per USD by Indian fiscal year, same rates as indian_market_comparison.csv
FX_BY_FY = {"FY22": 74.5, "FY23": 80.4, "FY24": 82.8, "FY25": 84.5}

ANOMALY_LABELS = {
    "Net_Income_Change": "Net income, change from a year earlier ($B)",
    "Operating_Margin_Change": "Operating margin, change from a year earlier (pts)",
    "AWS_Margin_Change": "AWS margin, change from a year earlier (pts)",
    "Revenue_YoY": "Revenue growth from a year earlier (%)",
}

# Context for flagged quarters. Rivian amounts are quoted from Amazon's earnings releases.
QUARTER_NOTES = {
    "2021Q1": "Compared with Q1 2020, which was mostly before the pandemic jump in online orders.",
    "2021Q2": "Still compared with an early pandemic quarter. Growth settled to 15% the next quarter.",
    "2022Q1": "Includes a $7.6B pre-tax loss on the Rivian stake. Operating income stayed positive.",
    "2022Q2": "Includes a $3.9B pre-tax loss on the Rivian stake.",
    "2022Q4": "Includes a $2.3B pre-tax loss on the Rivian stake, against an $11.8B gain a year earlier.",
}


def load_quarterly(path):
    return pd.read_csv(path)


def add_quarterly_metrics(df):
    df = df.sort_values(["Year", "Qtr"]).reset_index(drop=True).copy()
    df["Revenue_QoQ"] = df["Total_Revenue"].pct_change() * 100
    df["Revenue_YoY"] = df["Total_Revenue"].pct_change(SEASON) * 100
    df["Revenue_TTM"] = df["Total_Revenue"].rolling(SEASON).sum()
    df["Operating_Income_TTM"] = df["Operating_Income"].rolling(SEASON).sum()
    df["Operating_Margin"] = df["Operating_Income"] / df["Total_Revenue"] * 100
    df["Operating_Margin_TTM"] = df["Operating_Income_TTM"] / df["Revenue_TTM"] * 100
    df["AWS_Margin"] = df["AWS_Operating_Income"] / df["AWS_Revenue"] * 100
    df["Net_Income_Change"] = df["Net_Income"].diff(SEASON) / 1000
    df["Operating_Margin_Change"] = df["Operating_Margin"].diff(SEASON)
    df["AWS_Margin_Change"] = df["AWS_Margin"].diff(SEASON)
    # Advertising was not reported separately for Q1 and Q2 2020, so the mix is empty there
    df["Retail_Revenue"] = df["Total_Revenue"] - df["AWS_Revenue"] - df["Advertising"]
    for column in ("AWS_Revenue", "Advertising", "Retail_Revenue"):
        df[f"{column}_Share"] = df[column] / df["Total_Revenue"] * 100
    return df


def add_indian_usd(df):
    df = df.copy()
    rate = df["Fiscal_Quarter"].str[-4:].map(FX_BY_FY)
    df["Revenue_USD_Mn"] = df["Revenue_INR_Mn"] / rate
    df["Net_Income_USD_Mn"] = df["Net_Income_INR_Mn"] / rate
    return df


def build_peer_quarters(amazon_df, indian_df):
    """One row per company and calendar quarter, with growth and net margin."""
    amazon = amazon_df[["Quarter", "Total_Revenue", "Net_Income"]].rename(
        columns={"Total_Revenue": "Revenue_USD_Mn", "Net_Income": "Net_Income_USD_Mn"}
    )
    amazon["Revenue_Local"] = amazon["Revenue_USD_Mn"]
    amazon["Company"] = "Amazon"
    indian = add_indian_usd(indian_df).rename(
        columns={"Calendar_Quarter": "Quarter", "Revenue_INR_Mn": "Revenue_Local"}
    )
    columns = ["Company", "Quarter", "Revenue_USD_Mn", "Net_Income_USD_Mn", "Revenue_Local"]
    peers = pd.concat([amazon[columns], indian[columns]], ignore_index=True)
    peers = peers.sort_values(["Company", "Quarter"]).reset_index(drop=True)
    # Growth uses the reporting currency, so exchange rates do not distort it
    peers["Revenue_YoY"] = peers.groupby("Company")["Revenue_Local"].pct_change(SEASON) * 100
    peers["Net_Margin"] = peers["Net_Income_USD_Mn"] / peers["Revenue_USD_Mn"] * 100
    return peers.drop(columns="Revenue_Local")


def robust_z(series):
    """Modified z-score: distance from the median in units of the median absolute deviation."""
    median = series.median()
    mad = (series - median).abs().median()
    if pd.isna(mad) or mad == 0:
        return pd.Series(np.nan, index=series.index)
    return 0.6745 * (series - median) / mad


def detect_quarterly_anomalies(df, columns=tuple(ANOMALY_LABELS), threshold=ROBUST_THRESHOLD):
    """Flag quarters whose change from a year earlier is far from the usual change.

    Comparing with the same quarter a year earlier removes the holiday season and most of the trend.
    """
    results = {}
    for column in columns:
        part = df[["Quarter", "Year", "Qtr", column]].dropna().rename(columns={column: "Value"})
        part["Robust_Z"] = robust_z(part["Value"])
        part["Is_Anomaly"] = part["Robust_Z"].abs() > threshold
        part["Note"] = part["Quarter"].map(QUARTER_NOTES).where(part["Is_Anomaly"], "").fillna("")
        results[column] = part.reset_index(drop=True)
    return results


# ---------------------------------------------------------------------------
# Forecasting
# ---------------------------------------------------------------------------
def same_quarter_growth(y, horizon):
    """Same quarter last year times the growth of the last four quarters."""
    y = np.asarray(y, dtype=float)
    growth = y[-4:].sum() / y[-8:-4].sum()
    path = list(y)
    for _ in range(horizon):
        path.append(path[-SEASON] * growth)
    return np.array(path[len(y):])


def _design(start, n, seasonal):
    t = np.arange(start, start + n)
    columns = [np.ones(n), t]
    if seasonal:
        columns += [(t % SEASON == k).astype(float) for k in range(1, SEASON)]
    return np.column_stack(columns)


def straight_line(y, horizon, seasonal=False):
    y = np.asarray(y, dtype=float)
    beta = np.linalg.lstsq(_design(0, len(y), seasonal), y, rcond=None)[0]
    return _design(len(y), horizon, seasonal) @ beta


def seasonal_line(y, horizon):
    return straight_line(y, horizon, seasonal=True)


def holt_winters(y, horizon):
    # Imported here so the other pages do not pay for loading statsmodels
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    y = np.asarray(y, dtype=float)
    scale = y.mean()
    y = y / scale
    level = y[:SEASON].mean()
    trend = (y[SEASON:2 * SEASON].mean() - level) / SEASON
    model = ExponentialSmoothing(
        y, trend="add", seasonal="mul", seasonal_periods=SEASON, initialization_method="estimated",
    )
    # A single start can stop at a poor fit, and which one it finds changes with the processor.
    # Several fixed starts, keeping the smallest squared error, give the same answer everywhere.
    fits = [
        model.fit(use_brute=False, start_params=np.r_[a, a * b, (1 - a) * c, level, trend, y[:SEASON] / level])
        for a, b, c in product((0.2, 0.8), repeat=3)
    ]
    return np.asarray(min(fits, key=lambda fit: fit.sse).forecast(horizon)) * scale


MODELS = {
    "Last year plus growth": same_quarter_growth,
    "Seasonal line": seasonal_line,
    "Holt-Winters": holt_winters,
    "Straight line, no seasons": straight_line,
}


def mape(actual, predicted):
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    return float(np.mean(np.abs(predicted / actual - 1)) * 100)


def backtest(y, model, first_origin=12, max_horizon=4):
    """Rolling-origin error: refit at each quarter and forecast up to four quarters ahead."""
    y = np.asarray(y, dtype=float)
    errors = []
    for origin in range(first_origin, len(y)):
        horizon = min(max_horizon, len(y) - origin)
        predicted = model(y[:origin], horizon)
        errors.extend(np.abs(predicted / y[origin:origin + horizon] - 1) * 100)
    return float(np.mean(errors))


def compare_models(train, actual):
    """Score each model on the training window, then on quarters it never saw."""
    rows, paths = [], {}
    for name, model in MODELS.items():
        paths[name] = model(train, len(actual))
        rows.append({
            "Model": name,
            "Backtest_MAPE": backtest(train, model),
            "Holdout_MAPE": mape(actual, paths[name]),
        })
    table = pd.DataFrame(rows).sort_values("Backtest_MAPE").reset_index(drop=True)
    return table, paths


def next_quarters(last_quarter, n):
    year, qtr = int(last_quarter[:4]), int(last_quarter[-1])
    labels = []
    for _ in range(n):
        year, qtr = (year + 1, 1) if qtr == 4 else (year, qtr + 1)
        labels.append(f"{year}Q{qtr}")
    return labels
