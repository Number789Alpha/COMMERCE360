"""Forecasting, accuracy metrics, and chronological backtesting tests."""
from __future__ import annotations

import numpy as np

from forecasting.demand_forecasting import generate_demand_forecast
from forecasting.forecast_metrics import compute_forecast_metrics
from forecasting.model_comparison import compare_forecast_models


def test_forecast_metrics():
    yt = np.array([100.0, 200.0, 300.0])
    yp = np.array([110.0, 190.0, 300.0])
    m = compute_forecast_metrics(yt, yp)
    assert m["mae"] > 0
    assert m["rmse"] >= m["mae"]
    assert 0 <= m["mape"] <= 100
    assert 0 <= m["smape"] <= 100


def test_demand_forecast_and_coverage_guard():
    fc = generate_demand_forecast(industry="Food Delivery", company="Zomato", model_name="Regression (Weather + Holidays)", horizon_days=14)
    assert fc["sufficient_coverage"] is True
    assert len(fc["forecast_df"]) == 14
    assert (fc["forecast_df"]["upper_95"] >= fc["forecast_df"]["lower_95"]).all()

    # Low-sample UT should be blocked cleanly by coverage guard
    fc_low = generate_demand_forecast(state_name="Lakshadweep", horizon_days=14)
    assert fc_low["sufficient_coverage"] is False


def test_model_comparison_runs_all_models():
    bt = compare_forecast_models(industry="Food Delivery", company="Zomato", test_days=10)
    assert len(bt) == 6
    assert set(["mae", "rmse", "mape_pct", "smape_pct"]).issubset(bt.columns)
