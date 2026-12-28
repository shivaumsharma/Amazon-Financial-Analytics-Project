from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from chart_style import AQUA, BLUE, COMPANY_COLORS, GRAY, ORANGE, RED, tidy
from quarterly import (
    ANOMALY_LABELS,
    MODELS,
    ROBUST_THRESHOLD,
    add_quarterly_metrics,
    build_peer_quarters,
    detect_quarterly_anomalies,
    load_quarterly,
    next_quarters,
)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


@st.cache_data
def load_all():
    amazon = add_quarterly_metrics(load_quarterly(DATA_DIR / "amazon_quarterly.csv"))
    later = load_quarterly(DATA_DIR / "amazon_quarterly_holdout.csv")
    peers = build_peer_quarters(amazon, load_quarterly(DATA_DIR / "indian_quarterly.csv"))
    return amazon, later, peers


amazon, later, peers = load_all()
latest, year_ago = amazon.iloc[-1], amazon.iloc[-5]

st.title("Quarterly analysis")
st.caption(
    "Amazon, Q1 2020 to Q4 2024. Quarterly results are reviewed but not audited; only full years are "
    "audited. Every source is listed in data/SOURCES.md."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"{latest['Quarter']} revenue", f"${latest['Total_Revenue'] / 1000:.1f}B", f"{latest['Revenue_YoY']:+.1f}% YoY")
c2.metric("Operating margin", f"{latest['Operating_Margin']:.1f}%", f"{latest['Operating_Margin_Change']:+.1f} pts YoY")
c3.metric("AWS operating margin", f"{latest['AWS_Margin']:.1f}%", f"{latest['AWS_Margin_Change']:+.1f} pts YoY")
c4.metric("Advertising share of revenue", f"{latest['Advertising_Share']:.1f}%",
          f"{latest['Advertising_Share'] - year_ago['Advertising_Share']:+.1f} pts YoY")

# ---------------------------------------------------------------------------
st.header("Growth and margin")
left, right = st.columns(2)
with left:
    fig = go.Figure(go.Bar(x=amazon["Quarter"], y=amazon["Total_Revenue"] / 1000, marker_color=BLUE,
                           hovertemplate="$%{y:.1f}B<extra></extra>"))
    st.plotly_chart(tidy(fig.update_layout(title="Revenue peaks every fourth quarter"), "Revenue ($B)"),
                    width="stretch")
with right:
    full = amazon.dropna(subset=["Operating_Margin_TTM"])
    fig = go.Figure(go.Scatter(x=full["Quarter"], y=full["Operating_Margin_TTM"], mode="lines+markers",
                               line=dict(color=BLUE, width=2), marker=dict(size=8),
                               hovertemplate="%{y:.1f}%<extra></extra>"))
    st.plotly_chart(tidy(fig.update_layout(title="Operating margin over the last four quarters"), "Margin (%)"),
                    width="stretch")

st.header("Segment mix")
mix = amazon.dropna(subset=["Advertising"])
fig = go.Figure()
for column, name, color in (("Retail_Revenue_Share", "Retail", BLUE), ("AWS_Revenue_Share", "AWS", ORANGE),
                            ("Advertising_Share", "Ads", AQUA)):
    fig.add_bar(x=mix["Quarter"], y=mix[column], name=name, marker_color=color,
                marker_line=dict(color="white", width=1), hovertemplate="%{y:.1f}%")
fig.update_layout(barmode="stack", title="Share of revenue")
st.plotly_chart(tidy(fig, "Share (%)"), width="stretch")
st.caption(
    "Retail means stores, seller services, subscriptions and other sales. Amazon did not report "
    "advertising on its own for Q1 and Q2 2020, so the chart starts in Q3 2020."
)

# ---------------------------------------------------------------------------
st.header("Anomaly detection")
st.caption(
    "Each quarter is compared with the same quarter a year earlier, which removes the holiday season. "
    "The score measures how far that change is from the usual change, using the median so that one extreme "
    f"quarter cannot hide another. A score beyond {ROBUST_THRESHOLD} is flagged. There are 16 comparisons per metric."
)
anomalies = detect_quarterly_anomalies(amazon)
tabs = st.tabs(["Net income", "Operating margin", "AWS margin", "Revenue growth"])
for tab, (column, result) in zip(tabs, anomalies.items()):
    with tab:
        flagged = result[result["Is_Anomaly"]]
        normal = result[~result["Is_Anomaly"]]
        fig = go.Figure(go.Scatter(x=result["Quarter"], y=result["Value"], mode="lines", showlegend=False,
                                   line=dict(color=GRAY, width=1), hoverinfo="skip"))
        for part, name, color, symbol in ((normal, "Usual", BLUE, "circle"), (flagged, "Flagged", RED, "diamond")):
            fig.add_scatter(x=part["Quarter"], y=part["Value"], mode="markers", name=name,
                            marker=dict(color=color, size=11 if symbol == "diamond" else 8, symbol=symbol),
                            customdata=part["Robust_Z"], hovertemplate="%{y:.1f} (score %{customdata:.1f})")
        fig.update_xaxes(categoryorder="array", categoryarray=result["Quarter"])
        st.plotly_chart(tidy(fig.update_layout(title=ANOMALY_LABELS[column])), width="stretch",
                        key=f"anomaly_{column}")
        if flagged.empty:
            st.info("No quarter is flagged. The changes are large at times, but they come in steps, not jumps.")
        else:
            for row in flagged.itertuples():
                st.warning(f"**{row.Quarter}** (score {row.Robust_Z:.1f}). {row.Note}".replace("$", "\\$"))
st.markdown(
    "**What changed from the yearly test.** With five yearly points, 2024 operating margin was flagged. "
    "With quarters it is not: margin rose step by step from 2023. The outliers are the 2022 profits. Losses on "
    "Amazon's Rivian shares explain much of that drop, but not all of it: operating income also fell, from "
    "\\$24.9B in 2021 to \\$12.2B in 2022."
)

# ---------------------------------------------------------------------------
st.header("Revenue forecast, tested on quarters the models never saw")
train, actual = amazon["Total_Revenue"].tolist(), later["Total_Revenue"].tolist()
# Scored ahead of time by Python/score_forecasts.py, because loading statsmodels is slow on a small server
scores = pd.read_csv(DATA_DIR / "forecast_scores.csv")
best = scores.iloc[0]
path = MODELS[best["Model"]](train, len(actual))
m1, m2 = st.columns(2)
m1.metric("Average miss in the backtest", f"{best['Backtest_MAPE']:.1f}%")
m2.metric(f"Average miss, {later['Quarter'].iloc[0]} to {later['Quarter'].iloc[-1]}", f"{best['Holdout_MAPE']:.1f}%")

fig = go.Figure()
fig.add_scatter(x=amazon["Quarter"], y=amazon["Total_Revenue"] / 1000, name="Reported, used for training",
                mode="lines+markers", line=dict(color=BLUE, width=2), marker=dict(size=7), hovertemplate="$%{y:.1f}B")
fig.add_scatter(x=later["Quarter"], y=later["Total_Revenue"] / 1000, name="Reported later", mode="lines+markers",
                line=dict(color=AQUA, width=2), marker=dict(size=8), hovertemplate="$%{y:.1f}B")
fig.add_scatter(x=later["Quarter"], y=path / 1000, name="Forecast", mode="lines+markers",
                line=dict(color=ORANGE, width=2, dash="dash"), marker=dict(size=8, symbol="diamond"),
                hovertemplate="$%{y:.1f}B")
st.plotly_chart(tidy(fig.update_layout(title="Forecast made with data up to Q4 2024"), "Revenue ($B)"), width="stretch")

st.dataframe(
    scores.rename(columns={"Backtest_MAPE": "Average miss, backtest (%)", "Holdout_MAPE": "Average miss, 2025 on (%)"}).round(1),
    hide_index=True, width="stretch",
    column_config={c: st.column_config.NumberColumn(format="%.1f") for c in ("Average miss, backtest (%)", "Average miss, 2025 on (%)")},
)
st.markdown(
    f"Model picked: **{best['Model']}**. The model is picked by its backtest inside 2020 to 2024, not by how it did later. It takes the same "
    "quarter last year and adds the recent growth rate. It ran low from Q2 2025, because growth sped up. "
    "A straight line without seasons, the method used on the yearly page, had the worst backtest."
)

with st.expander("Forecast for the next four quarters"):
    everything = train + actual
    ahead = next_quarters(later["Quarter"].iloc[-1], 4)
    forecast = MODELS[best["Model"]](everything, 4)
    miss = best["Holdout_MAPE"] / 100
    st.dataframe(pd.DataFrame({
        "Quarter": ahead, "Forecast ($B)": (forecast / 1000).round(1),
        "Low ($B)": (forecast * (1 - miss) / 1000).round(1), "High ($B)": (forecast * (1 + miss) / 1000).round(1),
    }), hide_index=True, width="stretch")
    st.caption("Low and high use the average miss since 2025. They show a typical error, not a confidence interval.")

# ---------------------------------------------------------------------------
st.header("Amazon against Zomato, Swiggy and Nykaa")
metric = st.radio("Metric", ["Revenue growth", "Net margin"], horizontal=True)
column = "Revenue_YoY" if metric == "Revenue growth" else "Net_Margin"
fig = go.Figure()
for company, color in COMPANY_COLORS.items():
    part = peers[(peers["Company"] == company) & peers["Quarter"].between("2022Q2", "2024Q4")].dropna(subset=[column])
    fig.add_scatter(x=part["Quarter"], y=part[column], name=company, mode="lines+markers",
                    line=dict(color=color, width=2), marker=dict(size=8), hovertemplate="%{y:.1f}%")
fig.update_xaxes(categoryorder="category ascending")
title = "Revenue growth from a year earlier" if metric == "Revenue growth" else "Net profit as a share of revenue"
st.plotly_chart(tidy(fig.update_layout(title=title), "%"), width="stretch")

common = peers.dropna(subset=["Revenue_YoY"])
common = common[common.groupby("Quarter")["Company"].transform("count") == len(COMPANY_COLORS)]
rank = common[common["Quarter"] == common["Quarter"].max()].copy()
rank["Growth rank"] = rank["Revenue_YoY"].rank(ascending=False).astype(int)
rank["Margin rank"] = rank["Net_Margin"].rank(ascending=False).astype(int)
st.markdown(f"**Ranking in {rank['Quarter'].iloc[0]}, the latest quarter with all four companies**")
st.dataframe(
    rank.sort_values("Growth rank")[["Company", "Revenue_USD_Mn", "Revenue_YoY", "Growth rank", "Net_Margin", "Margin rank"]]
    .rename(columns={"Revenue_USD_Mn": "Revenue ($M)", "Revenue_YoY": "Growth (%)", "Net_Margin": "Net margin (%)"}).round(1),
    hide_index=True, width="stretch",
    column_config={c: st.column_config.NumberColumn(format="%.1f") for c in ("Growth (%)", "Net margin (%)")},
)
st.caption(
    "Swiggy listed in November 2024 and its quarterly results start in April 2023. Growth is measured in each "
    "company's own currency. Zomato bought Blinkit in August 2022, which lifts its growth until mid 2023."
)

with st.expander("View the quarterly dataset (USD millions)"):
    st.dataframe(amazon[["Quarter", "Total_Revenue", "Operating_Income", "Net_Income", "North_America_Revenue",
                         "International_Revenue", "AWS_Revenue", "Advertising", "CFO", "Capex"]],
                 hide_index=True, width="stretch")
