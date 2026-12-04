"""
Chronological Backtesting & Model Comparison across all 6 Commerce360 forecasting models.
"""
from __future__ import annotations

from typing import List, Optional

import pandas as pd

from forecasting.demand_forecasting import MIN_HISTORY_DAYS, _forecast_with_model, prepare_daily_series
from forecasting.forecast_metrics import compute_forecast_metrics

SUPPORTED_MODELS: List[str] = [
    "Moving Average",
    "Exponential Smoothing",
    "ARIMA",
    "SARIMA",
    "Prophet",
    "Regression (Weather + Holidays)",
]


def compare_forecast_models(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    target_metric: str = "orders",
    test_days: int = 14,
) -> pd.DataFrame:
    """Evaluate all candidate models on the same chronological holdout window."""
    ts = prepare_daily_series(
        industry=industry,
        company=company,
        state_name=state_name,
        target_metric=target_metric,
    )
    if ts.empty or len(ts) < MIN_HISTORY_DAYS:
        return pd.DataFrame()

    h = min(test_days, max(7, len(ts) // 5))
    train_df = ts.iloc[:-h].copy()
    test_df = ts.iloc[-h:].copy()
    y_true = test_df["y"].to_numpy()

    rows = []
    for m_name in SUPPORTED_MODELS:
        pred, _, _ = _forecast_with_model(train_df, h, m_name)
        m = compute_forecast_metrics(y_true, pred)
        rows.append(
            {
                "model_name": m_name,
                "mae": m["mae"],
                "rmse": m["rmse"],
                "mape_pct": m["mape"],
                "smape_pct": m["smape"],
                "test_horizon_days": h,
                "training_days": len(train_df),
                "data_class": "ESTIMATED_METRIC",
            }
        )
    return pd.DataFrame(rows).sort_values("rmse").reset_index(drop=True)
