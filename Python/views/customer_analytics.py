from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from chart_style import BLUE, BLUE_SCALE, ORANGE, tidy
from customer_analysis import (
    ALL_ORDERS,
    NEAR_PROMISE,
    average_retention,
    compare_delivery,
    load_customer_tables,
    repeat_rates,
    retention_matrix,
    sample_size_check,
)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "olist"


@st.cache_data
def load_all():
    return load_customer_tables(DATA_DIR)


tables = load_all()
groups = tables["late_delivery_groups"]
rates = repeat_rates(tables["repeat_summary"])
near_reviews = compare_delivery(groups, NEAR_PROMISE, "low_review")

st.title("Customer analytics")
st.caption(
    "Amazon does not publish customer-level data, so this page uses Olist: real, anonymised orders from a "
    "Brazilian online marketplace, 2016 to 2018. It shows how the analysis works. It says nothing about Amazon's customers."
)

c1, c2, c3 = st.columns(3)
c1.metric("Customers", f"{rates['customers']:,}")
c2.metric("Ordered more than once", f"{rates['repeat_pct']:.1f}%")
c3.metric("Came back on a later day", f"{rates['later_day_pct']:.1f}%")

# ---------------------------------------------------------------------------
st.header("Retention by first-order month")
matrix = retention_matrix(tables["cohort_retention"])
fig = go.Figure(go.Heatmap(
    z=matrix.values, x=[f"Month {m}" for m in matrix.columns], y=matrix.index, colorscale=BLUE_SCALE,
    zmin=0, zmax=0.8, xgap=2, ygap=2, colorbar=dict(title="%"),
    hovertemplate="First order %{y}<br>%{x}: %{z:.2f}% ordered again<extra></extra>",
))
fig.update_layout(title="Share of each cohort that ordered again", height=520, margin=dict(l=10, r=10, t=50, b=10))
fig.update_yaxes(autorange="reversed", type="category", showgrid=False)
fig.update_xaxes(showgrid=False)
st.plotly_chart(fig, width="stretch")
average = average_retention(tables["cohort_retention"])
st.markdown(
    f"Retention is very low. On average {average['Retention_Pct'].iloc[0]:.2f}% of customers order again one month "
    f"after their first order, and {average['Retention_Pct'].iloc[2]:.2f}% three months after. Newer cohorts look the "
    "same as older ones. Growth on this marketplace came from new customers, not from returning ones."
)
st.caption("Blank cells are months that had not happened yet when the data ends in August 2018.")
with st.expander("View the retention table (%)"):
    st.dataframe(matrix.round(2), width="stretch")

# ---------------------------------------------------------------------------
st.header("Does a late delivery drive customers away?")
st.markdown(
    "Nobody can run an A/B test that delivers parcels late on purpose. This is a natural comparison instead. "
    "Orders that arrive just before the promised date and just after it are similar, so the gap between them is a "
    "fairer estimate than comparing all late orders with all others.\n\n"
    "* **Hypothesis:** a late first delivery lowers the chance of a new order in the next 90 days.\n"
    "* **No-effect hypothesis:** late and on-time customers come back equally often.\n"
    "* **Main group:** first orders delivered from 4 days before to 5 days after the promised date.\n"
    "* **Second outcome:** a review of 1 or 2 stars."
)

st.subheader("1. Is the sample big enough?")
drop = st.slider("Smallest fall in repeat purchase worth finding", 10, 80, 20, step=5, format="%d%%")
check = sample_size_check(groups, NEAR_PROMISE, "repeat_90d", drop / 100)
s1, s2, s3 = st.columns(3)
s1.metric("Repeat rate when on time", f"{check['base_rate'] * 100:.2f}%")
s2.metric("Customers needed in each group", f"{check['needed_per_group']:,}")
s3.metric("Late customers available", f"{check['n_late']:,}")
message = (
    f"These groups can reliably detect a change of about {check['smallest_detectable'] * 100:.2f} points or more, "
    f"on a base of {check['base_rate'] * 100:.2f}%. (5% significance, 80% power.)"
)
if check["needed_per_group"] > check["n_late"]:
    st.warning(f"Not big enough for a {drop}% fall. {message}")
else:
    st.success(f"Big enough for a {drop}% fall. {message}")

st.subheader("2. Test results")
rows = []
for window in (NEAR_PROMISE, ALL_ORDERS):
    for outcome, label in (("repeat_90d", "Ordered again"), ("low_review", "Low review")):
        result = compare_delivery(groups, window, outcome)
        adjusted = tables["late_delivery_adjusted"].query("Window == @window and Outcome == @outcome").iloc[0]
        rows.append({
            "Orders": "Near the promise" if window == NEAR_PROMISE else "All", "Outcome": label,
            "On time (%)": result["rate_a"] * 100, "Late (%)": result["rate_b"] * 100,
            "Gap (pts)": result["diff"] * 100,
            "95% interval (pts)": f"{result['ci_low'] * 100:.2f} to {result['ci_high'] * 100:.2f}",
            "p-value": "< 0.001" if result["p_value"] < 0.001 else f"{result['p_value']:.3f}",
            "Adjusted gap (pts)": adjusted["Adjusted_Diff"] * 100,
        })
st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
st.caption(
    "Near the promise means from 4 days before to 5 days after it. Two-proportion z-test. The adjusted column also holds order month, state, order value and promised delivery "
    "time fixed. No correction is made for testing two outcomes."
)

by_day = tables["reviews_by_day"]
fig = go.Figure()
for part, name, color in ((by_day[by_day["Days_Late"] <= 0], "On time", BLUE), (by_day[by_day["Days_Late"] > 0], "Late", ORANGE)):
    fig.add_bar(x=part["Days_Late"], y=part["Low_Review_Pct"], name=name, marker_color=color,
                customdata=part["Reviews"], hovertemplate="%{y:.1f}% of %{customdata:,} reviews")
fig.update_layout(title="Low reviews by delivery day", bargap=0.15)
fig = tidy(fig, "Low reviews (%)")
fig.update_xaxes(title_text="Days after the promised date", dtick=2)
st.plotly_chart(fig, width="stretch")

near_repeat = compare_delivery(groups, NEAR_PROMISE, "repeat_90d")
all_repeat = compare_delivery(groups, ALL_ORDERS, "repeat_90d")
st.subheader("3. Conclusion")
st.success(
    f"**Late deliveries clearly hurt reviews.** Near the promised date, low reviews go from "
    f"{near_reviews['rate_a'] * 100:.0f}% to {near_reviews['rate_b'] * 100:.0f}% when the order is late.\n\n"
    f"**There is no proof that they stop customers from coming back.** Across all orders the gap looks real "
    f"(p = {all_repeat['p_value']:.3f}), but near the promised date it does not (p = {near_repeat['p_value']:.2f}). "
    f"The interval runs from {near_repeat['ci_low'] * 100:.2f} to {near_repeat['ci_high'] * 100:+.2f} points, "
    "so a real effect of either sign is still possible. Too few customers return at all to settle it."
)
st.markdown(
    "**What I would do next:** fix late deliveries for the sake of ratings, and test ways to bring customers back "
    "separately, because nothing here shows that on-time delivery alone makes them return."
)

with st.expander("Are the two groups alike, and what could be wrong?"):
    balance = groups[groups["Window"] == NEAR_PROMISE][
        ["Group", "Customers", "Avg_Order_Value_BRL", "Avg_Freight_BRL", "Sao_Paulo_Share_Pct", "Avg_Promised_Days"]]
    st.dataframe(balance.rename(columns={
        "Avg_Order_Value_BRL": "Order value (BRL)", "Avg_Freight_BRL": "Freight (BRL)",
        "Sao_Paulo_Share_Pct": "From Sao Paulo (%)", "Avg_Promised_Days": "Promised days"}).round(1),
        hide_index=True, width="stretch")
    st.markdown(
        "* The groups are close but not equal. Late orders come less often from Sao Paulo and cost a bit more to "
        "ship. The adjusted column corrects for this and gives the same answer.\n"
        "* Delivery was not random, so this is weaker proof than an A/B test.\n"
        "* Olist sends the review request on delivery or on the promised date. Some late customers "
        "reviewed before the parcel came, which makes the review gap larger.\n"
        "* I looked at both groups while designing this test, so treat it as exploratory."
    )
st.caption(
    "Data: Brazilian E-Commerce Public Dataset by Olist, Kaggle, CC BY-NC-SA 4.0. "
    "The summary tables in data/olist are shared under the same licence."
)
