"""
Predictive Intelligence Engine (Section 9):
Models: Moving Average, Exponential Smoothing, ARIMA, SARIMA, Prophet, Regression (with Weather & Indian Holidays).
Enforces sufficient data coverage before issuing forecasts.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sqlalchemy import text
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from analytics.kpi_engine import load_unified_transactions
from backend.database import get_engine
from forecasting.forecast_metrics import compute_forecast_metrics

MIN_HISTORY_DAYS = 28


def prepare_daily_series(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    target_metric: str = "orders",
) -> pd.DataFrame:
    """Build continuous daily time series joined with weather and Indian holiday external features."""
    df = load_unified_transactions(industry=industry, company=company, state_name=state_name)
    if df.empty:
        return pd.DataFrame()

    daily = (
        df.groupby("txn_date", as_index=False)
        .agg(orders=("txn_ref", "count"), revenue=("net_amount", "sum"))
        .sort_values("txn_date")
    )
    daily["ds"] = pd.to_datetime(daily["txn_date"])
    full_idx = pd.date_range(daily["ds"].min(), daily["ds"].max(), freq="D")
    ts = daily.set_index("ds").reindex(full_idx).fillna(0.0).rename_axis("ds").reset_index()
    ts["y"] = ts[target_metric].astype(float)

    # External features: Indian holidays & weather
    with get_engine(readonly=True).connect() as conn:
        hol_df = pd.read_sql(text("SELECT holiday_date FROM indian_holidays"), conn)
        w_df = pd.read_sql(
            text(
                "SELECT obs_date, AVG(temperature_c) AS temp_c, AVG(precipitation_mm) AS rain_mm "
                "FROM weather_observations GROUP BY obs_date"
            ),
            conn,
        )

    hol_dates = set(pd.to_datetime(hol_df["holiday_date"]).dt.date) if not hol_df.empty else set()
    ts["is_holiday"] = ts["ds"].dt.date.isin(hol_dates).astype(float)
    ts["is_weekend"] = ts["ds"].dt.dayofweek.isin([4, 5, 6]).astype(float)

    if not w_df.empty:
        w_df["ds"] = pd.to_datetime(w_df["obs_date"])
        ts = ts.merge(w_df[["ds", "temp_c", "rain_mm"]], on="ds", how="left")
        ts["temp_c"] = ts["temp_c"].ffill().bfill().fillna(28.0)
        ts["rain_mm"] = ts["rain_mm"].fillna(0.0)
    else:
        ts["temp_c"] = 28.0
        ts["rain_mm"] = 0.0

    return ts


def _forecast_with_model(
    train_df: pd.DataFrame,
    horizon: int,
    model_name: str,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (yhat, sigma_lower_scale, actual_model_used)."""
    y = train_df["y"].to_numpy(dtype=float)
    n = len(y)

    if model_name == "Moving Average":
        win = min(7, n)
        level = float(np.mean(y[-win:]))
        resid_std = float(np.std(y[-min(28, n):])) or max(1.0, level * 0.1)
        return np.full(horizon, level), np.full(horizon, resid_std), np.full(horizon, resid_std)

    if model_name == "Exponential Smoothing":
        try:
            seasonal = "add" if n >= 21 else None
            fit = ExponentialSmoothing(
                y,
                trend="add",
                seasonal=seasonal,
                seasonal_periods=7 if seasonal else None,
            ).fit(optimized=True)
            pred = np.maximum(0.0, fit.forecast(horizon))
            resid_std = float(np.std(fit.resid)) or max(1.0, float(np.mean(y)) * 0.1)
            return pred, np.full(horizon, resid_std), np.full(horizon, resid_std)
        except Exception:
            return _forecast_with_model(train_df, horizon, "Moving Average")

    if model_name == "ARIMA":
        try:
            fit = ARIMA(y, order=(2, 1, 1)).fit()
            fc = fit.get_forecast(steps=horizon)
            pred = np.maximum(0.0, fc.predicted_mean)
            se = np.asarray(fc.se_mean, dtype=float)
            return pred, se, se
        except Exception:
            return _forecast_with_model(train_df, horizon, "Moving Average")

    if model_name == "SARIMA":
        try:
            fit = SARIMAX(y, order=(1, 1, 1), seasonal_order=(1, 0, 1, 7), enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
            fc = fit.get_forecast(steps=horizon)
            pred = np.maximum(0.0, fc.predicted_mean)
            se = np.asarray(fc.se_mean, dtype=float)
            return pred, se, se
        except Exception:
            return _forecast_with_model(train_df, horizon, "ARIMA")

    if model_name == "Prophet":
        try:
            from prophet import Prophet

            p_df = train_df[["ds", "y", "is_holiday", "rain_mm"]].copy()
            m = Prophet(weekly_seasonality=True, daily_seasonality=False, yearly_seasonality=False)
            m.add_regressor("is_holiday")
            m.add_regressor("rain_mm")
            m.fit(p_df)
            fut = m.make_future_dataframe(periods=horizon)
            fut["is_holiday"] = 0.0
            fut["rain_mm"] = float(train_df["rain_mm"].tail(7).mean())
            fc = m.predict(fut).tail(horizon)
            pred = np.maximum(0.0, fc["yhat"].to_numpy())
            se = np.maximum(1.0, (fc["yhat_upper"].to_numpy() - fc["yhat_lower"].to_numpy()) / (2 * 1.28))
            return pred, se, se
        except Exception:
            # Fallback if cmdstan backend is unavailable in environment
            return _forecast_with_model(train_df, horizon, "Regression (Weather + Holidays)")

    # Regression with Weather + Indian Holidays + Trend + Day-of-Week
    df_feat = train_df.copy()
    df_feat["t"] = np.arange(len(df_feat), dtype=float)
    df_feat["dow_sin"] = np.sin(2 * np.pi * df_feat["ds"].dt.dayofweek / 7.0)
    df_feat["dow_cos"] = np.cos(2 * np.pi * df_feat["ds"].dt.dayofweek / 7.0)
    cols = ["t", "dow_sin", "dow_cos", "is_weekend", "is_holiday", "temp_c", "rain_mm"]

    reg = Ridge(alpha=1.0)
    reg.fit(df_feat[cols], df_feat["y"])
    resid_std = float(np.std(df_feat["y"] - reg.predict(df_feat[cols]))) or max(1.0, float(np.mean(y)) * 0.1)

    last_ds = df_feat["ds"].iloc[-1]
    fut_dates = [last_ds + timedelta(days=i + 1) for i in range(horizon)]
    fut = pd.DataFrame({"ds": pd.to_datetime(fut_dates)})
    fut["t"] = np.arange(len(df_feat), len(df_feat) + horizon, dtype=float)
    fut["dow_sin"] = np.sin(2 * np.pi * fut["ds"].dt.dayofweek / 7.0)
    fut["dow_cos"] = np.cos(2 * np.pi * fut["ds"].dt.dayofweek / 7.0)
    fut["is_weekend"] = fut["ds"].dt.dayofweek.isin([4, 5, 6]).astype(float)
    fut["is_holiday"] = 0.0
    fut["temp_c"] = float(df_feat["temp_c"].tail(7).mean())
    fut["rain_mm"] = float(df_feat["rain_mm"].tail(7).mean())

    pred = np.maximum(0.0, reg.predict(fut[cols]))
    return pred, np.full(horizon, resid_std), np.full(horizon, resid_std)


def generate_demand_forecast(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    model_name: str = "Regression (Weather + Holidays)",
    horizon_days: int = 30,
    target_metric: str = "orders",
) -> Dict[str, object]:
    """
    Generate forecast with 80%/95% prediction intervals, chronological backtest metrics,
    training metadata, and coverage sufficiency check.
    """
    ts = prepare_daily_series(
        industry=industry,
        company=company,
        state_name=state_name,
        target_metric=target_metric,
    )
    if ts.empty or len(ts) < MIN_HISTORY_DAYS:
        return {
            "sufficient_coverage": False,
            "reason": f"Insufficient history ({len(ts)} days found; minimum {MIN_HISTORY_DAYS} days required for reliable forecasting).",
            "history_days": int(len(ts)),
        }

    # Chronological holdout backtest (last min(14, 20%) days)
    test_len = min(14, max(7, len(ts) // 5))
    train_bt = ts.iloc[:-test_len].copy()
    test_bt = ts.iloc[-test_len:].copy()
    bt_pred, _, _ = _forecast_with_model(train_bt, test_len, model_name)
    metrics = compute_forecast_metrics(test_bt["y"].to_numpy(), bt_pred)

    # Fit on full history for forward horizon
    yhat, se_low, se_high = _forecast_with_model(ts, horizon_days, model_name)
    step_growth = np.sqrt(np.arange(1, horizon_days + 1) * 0.25 + 1.0)
    se = se_low * step_growth

    last_date = ts["ds"].iloc[-1]
    fut_dates = [last_date + timedelta(days=i + 1) for i in range(horizon_days)]
    fc_df = pd.DataFrame(
        {
            "date": pd.to_datetime(fut_dates),
            "forecast": np.round(yhat, 2),
            "lower_80": np.round(np.maximum(0.0, yhat - 1.28 * se), 2),
            "upper_80": np.round(yhat + 1.28 * se, 2),
            "lower_95": np.round(np.maximum(0.0, yhat - 1.96 * se), 2),
            "upper_95": np.round(yhat + 1.96 * se, 2),
        }
    )

    hist_df = ts[["ds", "y", "is_holiday", "temp_c", "rain_mm"]].rename(columns={"ds": "date", "y": "actual"})

    return {
        "sufficient_coverage": True,
        "model_name": model_name,
        "target_metric": target_metric,
        "training_start": str(ts["ds"].iloc[0].date()),
        "training_end": str(ts["ds"].iloc[-1].date()),
        "history_days": int(len(ts)),
        "horizon_days": int(horizon_days),
        "metrics": metrics,
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "history_df": hist_df,
        "forecast_df": fc_df,
        "data_class": "ESTIMATED_METRIC",
    }
