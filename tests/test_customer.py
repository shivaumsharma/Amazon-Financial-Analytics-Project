import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import confint_proportions_2indep, proportion_effectsize, proportions_ztest

import build_customer_tables as builder
from customer_analysis import (
    ALL_ORDERS, NEAR_PROMISE, average_retention, compare_delivery, load_customer_tables, repeat_rates, retention_matrix,
    sample_size_check,
)
from experiment import minimum_detectable_effect, required_sample_size, two_proportion_test


@pytest.fixture
def tables(root):
    return load_customer_tables(root / "data" / "olist")


def test_two_proportion_test_matches_statsmodels():
    ours = two_proportion_test(48, 4911, 15, 2088)
    z, p = proportions_ztest([15, 48], [2088, 4911])
    low, high = confint_proportions_2indep(15, 2088, 48, 4911, method="wald")
    assert (ours["z"], ours["p_value"]) == pytest.approx((z, p))
    assert (ours["ci_low"], ours["ci_high"]) == pytest.approx((low, high))


def test_sample_size_is_close_to_statsmodels():
    theirs = NormalIndPower().solve_power(abs(proportion_effectsize(0.10, 0.12)), power=0.8, alpha=0.05)
    assert required_sample_size(0.10, 0.12) == pytest.approx(theirs, rel=0.01)


def test_statistics_edge_cases():
    assert two_proportion_test(0, 50, 0, 50)["p_value"] == 1
    with pytest.raises(ValueError):
        two_proportion_test(0, 0, 1, 10)
    with pytest.raises(ValueError):
        required_sample_size(0.1, 0.1)
    with pytest.raises(ValueError):
        required_sample_size(0, 0.1)
    assert minimum_detectable_effect(0.01, 1000, 1000) > minimum_detectable_effect(0.01, 10000, 10000)


def test_headline_numbers(tables):
    rates = repeat_rates(tables["repeat_summary"])
    assert (rates["customers"], round(rates["repeat_pct"], 2), round(rates["later_day_pct"], 2)) == (94990, 3.04, 2.17)
    groups = tables["late_delivery_groups"]
    reviews, repeat = (compare_delivery(groups, NEAR_PROMISE, o) for o in ("low_review", "repeat_90d"))
    assert (round(reviews["rate_a"], 3), round(reviews["rate_b"], 3)) == (0.136, 0.439)
    assert repeat["ci_low"] < 0 < repeat["ci_high"]
    assert compare_delivery(groups, ALL_ORDERS, "repeat_90d")["p_value"] < 0.05
    check = sample_size_check(groups, NEAR_PROMISE, "repeat_90d")
    assert check["needed_per_group"] > check["n_late"]


def test_retention_tables(tables):
    cohorts = tables["cohort_retention"]
    assert (cohorts.loc[cohorts["Month_Number"] == 0, "Retention_Pct"] == 100).all()
    assert (cohorts["Active_Customers"] <= cohorts["Cohort_Size"]).all()
    matrix = retention_matrix(cohorts)
    assert 0 not in matrix.columns
    assert matrix.loc["2018-07"].notna().sum() == 1  # only one later month was observed
    assert average_retention(cohorts)["Retention_Pct"].iloc[0] == pytest.approx(0.4826, abs=0.001)


@pytest.fixture
def small_store(tmp_path):
    """Three customers: A returns after 30 days, B returns on the same day, C has a canceled order."""
    orders = pd.DataFrame([
        ("o1", "c1", "delivered", "2017-01-05", "2017-01-10", "2017-01-15"),
        ("o2", "c2", "delivered", "2017-02-09", "2017-02-12", "2017-02-20"),
        ("o3", "c3", "delivered", "2017-01-07", "2017-01-20", "2017-01-18"),
        ("o4", "c4", "delivered", "2017-01-07", "2017-01-21", "2017-01-18"),
        ("o5", "c5", "canceled", "2017-01-08", None, "2017-01-18"),
    ], columns=["order_id", "customer_id", "order_status", "order_purchase_timestamp",
                "order_delivered_customer_date", "order_estimated_delivery_date"])
    people = pd.DataFrame({"customer_id": ["c1", "c2", "c3", "c4", "c5"], "customer_unique_id": list("AABBC"), "customer_state": "SP"})
    orders.to_csv(tmp_path / "olist_orders_dataset.csv", index=False)
    people.to_csv(tmp_path / "olist_customers_dataset.csv", index=False)
    pd.DataFrame({"order_id": ["o1", "o1", "o3"], "price": [10, 5, 20], "freight_value": 1}).to_csv(
        tmp_path / "olist_order_items_dataset.csv", index=False)
    pd.DataFrame({"order_id": ["o1", "o3", "o3"], "review_score": [5, 1, 4],
                  "review_answer_timestamp": ["2017-01-11", "2017-01-21", "2017-01-25"]}).to_csv(
        tmp_path / "olist_order_reviews_dataset.csv", index=False)
    return tmp_path


def test_builder_on_a_small_store(small_store):
    orders = builder.load_orders(small_store)
    assert len(orders) == 4  # the canceled order is gone
    summary = builder.repeat_summary(orders).set_index("Metric")["Value"]
    assert (summary["Customers"], summary["Repeat_Customers"], summary["Repeat_Customers_On_A_Later_Day"]) == (2, 2, 1)

    cohorts = builder.cohort_table(orders.assign()).query("Cohort == '2017-01'").set_index("Month_Number")
    assert cohorts.loc[1, "Active_Customers"] == 1 and cohorts.loc[1, "Cohort_Size"] == 2

    first = builder.first_orders(orders, small_store).set_index("customer_unique_id")
    assert first["price"].to_dict() == {"A": 15, "B": 20}
    assert first["late"].to_dict() == {"A": 0, "B": 1}
    assert first["low_review"].to_dict() == {"A": 0, "B": 1}  # B's first answer counts, not the later one
    assert first["repeat_90d"].to_dict() == {"A": 1, "B": 0}  # B's second order came before delivery
