"""Turn the raw Olist files into the small summary tables used by the customer page.

Usage:  python Python/build_customer_tables.py <folder with the Olist csv files>
        python Python/build_customer_tables.py --download   (needs: pip install kagglehub)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "olist"
FIRST_MONTH, LAST_MONTH = "2017-01", "2018-08"  # earlier and later months hold only a few orders
DATA_END = pd.Timestamp("2018-08-29")  # last day with a normal flow of orders
FOLLOW_UP_DAYS = 90
WINDOW_DAYS = 5


def load_orders(folder):
    orders = pd.read_csv(
        folder / "olist_orders_dataset.csv",
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                     "order_estimated_delivery_date"],
    )
    customers = pd.read_csv(folder / "olist_customers_dataset.csv")
    orders = orders.merge(
        customers[["customer_id", "customer_unique_id", "customer_state"]],
        on="customer_id", how="left", validate="one_to_one",
    )
    orders = orders[~orders["order_status"].isin(["canceled", "unavailable"])]
    orders["order_month"] = orders["order_purchase_timestamp"].dt.to_period("M")
    return orders.sort_values(["order_purchase_timestamp", "order_id"]).reset_index(drop=True)


def cohort_table(orders):
    """Share of each first-order month that ordered again k months later."""
    first_month = orders.groupby("customer_unique_id")["order_month"].min().rename("cohort")
    data = orders.join(first_month, on="customer_unique_id")
    data = data[(data["cohort"] >= FIRST_MONTH) & (data["order_month"] <= LAST_MONTH)].copy()
    data["month_number"] = (data["order_month"] - data["cohort"]).apply(lambda gap: gap.n)
    counts = data.groupby(["cohort", "month_number"])["customer_unique_id"].nunique()

    rows = []
    for cohort in pd.period_range(FIRST_MONTH, LAST_MONTH, freq="M"):
        size = counts.get((cohort, 0), 0)
        if size == 0:
            continue
        # Later months are not observed yet, so they are left out instead of counted as zero
        for month in range((pd.Period(LAST_MONTH, "M") - cohort).n + 1):
            active = counts.get((cohort, month), 0)
            rows.append({"Cohort": str(cohort), "Month_Number": month, "Cohort_Size": size,
                         "Active_Customers": active, "Retention_Pct": active / size * 100})
    return pd.DataFrame(rows)


def repeat_summary(orders):
    grouped = orders.groupby("customer_unique_id")["order_purchase_timestamp"]
    n_orders, first, last = grouped.size(), grouped.min(), grouped.max()
    repeat = n_orders > 1
    later_day = first.dt.normalize() < last.dt.normalize()
    return pd.DataFrame([
        {"Metric": "Orders", "Value": len(orders)},
        {"Metric": "Customers", "Value": len(n_orders)},
        {"Metric": "Repeat_Customers", "Value": int(repeat.sum())},
        {"Metric": "Repeat_Customers_On_A_Later_Day", "Value": int(later_day.sum())},
    ])


def first_orders(orders, folder):
    """First order per customer, delivered early enough to watch the next 90 days."""
    items = pd.read_csv(folder / "olist_order_items_dataset.csv").groupby("order_id").agg(
        price=("price", "sum"), freight=("freight_value", "sum")).reset_index()
    reviews = pd.read_csv(folder / "olist_order_reviews_dataset.csv")
    reviews = reviews.sort_values("review_answer_timestamp").drop_duplicates("order_id")

    first = orders.drop_duplicates("customer_unique_id")
    first = first[(first["order_status"] == "delivered") & first["order_delivered_customer_date"].notna()]
    first = first[(first["order_month"] >= FIRST_MONTH)
                  & (first["order_delivered_customer_date"] <= DATA_END - pd.Timedelta(days=FOLLOW_UP_DAYS))]
    first = first.merge(items, on="order_id", how="left").merge(
        reviews[["order_id", "review_score"]], on="order_id", how="left")

    first["days_late"] = (first["order_delivered_customer_date"].dt.normalize()
                          - first["order_estimated_delivery_date"].dt.normalize()).dt.days
    first["late"] = (first["days_late"] > 0).astype(int)
    first["promised_days"] = (first["order_estimated_delivery_date"] - first["order_purchase_timestamp"]).dt.days
    first["low_review"] = (first["review_score"] <= 2).astype(float).where(first["review_score"].notna())

    delivered = first[["customer_unique_id", "order_id", "order_delivered_customer_date"]]
    later = orders[["customer_unique_id", "order_id", "order_purchase_timestamp"]].merge(
        delivered, on="customer_unique_id", suffixes=("", "_first"))
    gap = (later["order_purchase_timestamp"] - later["order_delivered_customer_date"]).dt.total_seconds() / 86400
    came_back = later[(later["order_id"] != later["order_id_first"]) & (gap > 0) & (gap <= FOLLOW_UP_DAYS)]
    first["repeat_90d"] = first["customer_unique_id"].isin(came_back["customer_unique_id"]).astype(int)
    return first


def windows(first):
    near = first["days_late"].between(1 - WINDOW_DAYS, WINDOW_DAYS)
    return {"All first orders": first, "Within 5 days of the promise": first[near]}


def group_table(first):
    rows = []
    for name, data in windows(first).items():
        for late, group in data.groupby("late"):
            rows.append({
                "Window": name, "Group": "Late" if late else "On time", "Customers": len(group),
                "Repeat_90d": int(group["repeat_90d"].sum()),
                "Reviewed": int(group["low_review"].notna().sum()),
                "Low_Reviews": int(group["low_review"].sum()),
                "Avg_Order_Value_BRL": group["price"].mean(), "Avg_Freight_BRL": group["freight"].mean(),
                "Sao_Paulo_Share_Pct": (group["customer_state"] == "SP").mean() * 100,
                "Avg_Promised_Days": group["promised_days"].mean(),
            })
    return pd.DataFrame(rows).round(3)


def adjusted_effects(first):
    """Late minus on time, holding order month, state, order value and promised days fixed."""
    import statsmodels.formula.api as smf

    first = first.assign(month=first["order_month"].astype(str), log_price=np.log1p(first["price"]))
    rows = []
    for name, data in windows(first).items():
        for outcome in ("repeat_90d", "low_review"):
            sample = data.dropna(subset=[outcome, "price"])
            fit = smf.ols(f"{outcome} ~ late + C(month) + C(customer_state) + log_price + promised_days",
                          sample).fit(cov_type="HC1")
            low, high = fit.conf_int().loc["late"]
            rows.append({"Window": name, "Outcome": outcome, "Customers": len(sample),
                         "Adjusted_Diff": fit.params["late"], "CI_Low": low, "CI_High": high,
                         "P_Value": fit.pvalues["late"]})
    return pd.DataFrame(rows).round(6)


def reviews_by_day(first, span=10):
    data = first[first["days_late"].between(-span, span) & first["review_score"].notna()]
    table = data.groupby("days_late").agg(
        Reviews=("review_score", "size"), Avg_Score=("review_score", "mean"),
        Low_Review_Pct=("low_review", lambda share: share.mean() * 100)).reset_index()
    return table.rename(columns={"days_late": "Days_Late"}).round(3)


def build(folder, out_dir=OUT_DIR):
    folder, out_dir = Path(folder), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    orders = load_orders(folder)
    first = first_orders(orders, folder)
    tables = {
        "cohort_retention": cohort_table(orders).round(4),
        "repeat_summary": repeat_summary(orders),
        "late_delivery_groups": group_table(first),
        "late_delivery_adjusted": adjusted_effects(first),
        "reviews_by_day": reviews_by_day(first),
    }
    for name, table in tables.items():
        table.to_csv(out_dir / f"{name}.csv", index=False)
    return tables


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--download":
        import kagglehub
        source = kagglehub.dataset_download("olistbr/brazilian-ecommerce")
    else:
        source = sys.argv[1]
    for table_name, result in build(source).items():
        print(f"\n{table_name}\n{result.head(12).to_string(index=False)}")
