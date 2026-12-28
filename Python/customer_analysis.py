"""Loads the Olist summary tables and prepares the views on the customer page."""
import pandas as pd

from experiment import minimum_detectable_effect, required_sample_size, two_proportion_test

TABLES = ("cohort_retention", "repeat_summary", "late_delivery_groups", "late_delivery_adjusted", "reviews_by_day")
ALL_ORDERS, NEAR_PROMISE = "All first orders", "Within 5 days of the promise"


def load_customer_tables(folder):
    return {name: pd.read_csv(folder / f"{name}.csv") for name in TABLES}


def retention_matrix(cohorts, max_month=12):
    """Rows are first-order months, columns are months since the first order. Month 0 is dropped (always 100)."""
    data = cohorts[cohorts["Month_Number"].between(1, max_month)]
    return data.pivot(index="Cohort", columns="Month_Number", values="Retention_Pct")


def average_retention(cohorts, max_month=12):
    """Average weighted by cohort size, using only cohorts observed for that long."""
    data = cohorts[cohorts["Month_Number"].between(1, max_month)]
    totals = data.groupby("Month_Number")[["Active_Customers", "Cohort_Size"]].sum()
    return (totals["Active_Customers"] / totals["Cohort_Size"] * 100).rename("Retention_Pct").reset_index()


def repeat_rates(summary):
    values = summary.set_index("Metric")["Value"]
    return {
        "customers": int(values["Customers"]), "orders": int(values["Orders"]),
        "repeat_pct": values["Repeat_Customers"] / values["Customers"] * 100,
        "later_day_pct": values["Repeat_Customers_On_A_Later_Day"] / values["Customers"] * 100,
    }


def compare_delivery(groups, window, outcome):
    """Late against on time for one outcome: 'repeat_90d' or 'low_review'."""
    success, total = {"repeat_90d": ("Repeat_90d", "Customers"), "low_review": ("Low_Reviews", "Reviewed")}[outcome]
    rows = groups[groups["Window"] == window].set_index("Group")
    on_time, late = rows.loc["On time"], rows.loc["Late"]
    result = two_proportion_test(on_time[success], on_time[total], late[success], late[total])
    result.update(n_on_time=int(on_time[total]), n_late=int(late[total]))
    return result


def sample_size_check(groups, window, outcome, relative_drop=0.2):
    result = compare_delivery(groups, window, outcome)
    base = result["rate_a"]
    return {
        "base_rate": base,
        "needed_per_group": required_sample_size(base, base * (1 - relative_drop)),
        "smallest_detectable": minimum_detectable_effect(base, result["n_on_time"], result["n_late"]),
        "n_late": result["n_late"],
    }
