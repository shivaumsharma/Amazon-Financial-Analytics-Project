import numpy as np
import pandas as pd
import pytest

from quarterly import (
    MODELS, add_quarterly_metrics, backtest, build_peer_quarters, compare_models, detect_quarterly_anomalies,
    holt_winters, next_quarters, robust_z, same_quarter_growth,
)
from score_forecasts import build as build_scores


def test_growth_and_rolling_sums(amazon):
    last = amazon.iloc[-1]
    assert last["Revenue_YoY"] == pytest.approx((187792 / 169961 - 1) * 100)
    assert last["Revenue_QoQ"] == pytest.approx((187792 / 158877 - 1) * 100)
    assert last["Revenue_TTM"] == 637959
    assert amazon["Revenue_TTM"].isna().sum() == 3


def test_metrics_do_not_depend_on_row_order(amazon):
    raw = amazon.iloc[:, :22]
    pd.testing.assert_frame_equal(add_quarterly_metrics(raw), add_quarterly_metrics(raw.sample(frac=1, random_state=1)))


def test_one_extreme_value_does_not_hide_another():
    scores = robust_z(pd.Series([1, 2, 1, 2, 1, 2, 100, 100]))
    assert (scores.iloc[-2:] > 3.5).all()


@pytest.mark.parametrize("values", [[], [5.0], [3.0, 3.0, 3.0], [np.nan, np.nan]])
def test_robust_z_without_spread_flags_nothing(values):
    assert not (robust_z(pd.Series(values, dtype=float)).abs() > 3.5).any()


def test_flagged_quarters(amazon):
    results = detect_quarterly_anomalies(amazon)
    flagged = {name: r.loc[r["Is_Anomaly"], "Quarter"].tolist() for name, r in results.items()}
    assert flagged == {
        "Net_Income_Change": ["2022Q1", "2022Q2", "2022Q4"], "Operating_Margin_Change": [],
        "AWS_Margin_Change": [], "Revenue_YoY": ["2021Q1", "2021Q2"],
    }
    assert all((r.loc[r["Is_Anomaly"], "Note"] != "").all() for r in results.values())


def test_anomaly_test_on_too_few_quarters(amazon):
    results = detect_quarterly_anomalies(add_quarterly_metrics(amazon.iloc[:3, :22]))
    assert all(r.empty for r in results.values())


def test_same_quarter_growth_by_hand():
    assert same_quarter_growth([10, 20, 30, 40, 20, 40, 60, 80], 5).tolist() == [40, 80, 120, 160, 80]


def test_backtest_only_uses_the_past():
    seen = []

    def spy(y, horizon):
        seen.append(len(y))
        return np.full(horizon, y[-1])

    assert backtest([100.0] * 20, spy) == 0
    assert seen == list(range(12, 20))


def test_model_is_picked_without_the_later_quarters(amazon, later):
    train = amazon["Total_Revenue"]
    table, _ = compare_models(train, later["Total_Revenue"])
    changed, _ = compare_models(train, later["Total_Revenue"] * 3)
    assert table["Model"].tolist() == changed["Model"].tolist()
    assert table["Backtest_MAPE"].is_monotonic_increasing
    assert set(table["Model"]) == set(MODELS)


def test_reported_forecast_errors(amazon, later):
    table, paths = compare_models(amazon["Total_Revenue"], later["Total_Revenue"])
    best = table.iloc[0]
    assert best["Model"] == "Last year plus growth"
    assert best["Backtest_MAPE"] == pytest.approx(1.67, abs=0.01)
    assert best["Holdout_MAPE"] == pytest.approx(3.38, abs=0.01)
    assert paths[best["Model"]][:4].sum() / 1000 == pytest.approx(708.1, abs=0.1)


def test_holt_winters_does_not_jump_on_rounding_noise(amazon):
    y = amazon["Total_Revenue"].to_numpy(dtype=float)
    noise = np.random.default_rng(0)
    scores = [backtest(y * (1 + 1e-12 * noise.standard_normal(len(y))), holt_winters) for _ in range(5)]
    assert scores == pytest.approx([3.511] * 5, abs=0.005)


def test_saved_scores_are_current(root):
    saved = pd.read_csv(root / "data" / "forecast_scores.csv")
    pd.testing.assert_frame_equal(saved, build_scores(), atol=0.02)


def test_next_quarters_cross_the_year():
    assert next_quarters("2026Q3", 3) == ["2026Q4", "2027Q1", "2027Q2"]


def test_peers_line_up_by_calendar_quarter(amazon, indian):
    peers = build_peer_quarters(amazon, indian)
    row = peers[(peers["Company"] == "Zomato") & (peers["Quarter"] == "2024Q4")].iloc[0]
    assert row["Revenue_YoY"] == pytest.approx((54050 / 32880 - 1) * 100)
    assert row["Revenue_USD_Mn"] == pytest.approx(54050 / 84.5)
    assert row["Net_Margin"] == pytest.approx(590 / 54050 * 100)
