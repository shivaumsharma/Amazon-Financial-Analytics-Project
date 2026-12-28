import numpy as np
import pytest

from forecasting import forecast_revenue


def test_polynomial_forecast_is_a_true_quadratic(annual):
    forecast, *_, metrics = forecast_revenue(annual)
    years = annual["Year"] - 2022
    curve = np.polyfit(years, annual["Total_Revenue"], 2)
    assert forecast["Polynomial_Forecast"].tolist() == pytest.approx(np.polyval(curve, [3, 4, 5]).tolist())
    assert metrics["polynomial_r2"] == pytest.approx(0.99338, abs=1e-5)
