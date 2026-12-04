"""
Forecast accuracy metrics (MAE, RMSE, MAPE, sMAPE).
"""
from __future__ import annotations

from typing import Dict

import numpy as np


def compute_forecast_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute MAE, RMSE, MAPE (%), and sMAPE (%)."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    if len(yt) == 0:
        return {"mae": 0.0, "rmse": 0.0, "mape": 0.0, "smape": 0.0}

    err = yt - yp
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))

    nonzero = yt != 0
    mape = float(np.mean(np.abs(err[nonzero] / yt[nonzero])) * 100.0) if np.any(nonzero) else 0.0

    denom = np.abs(yt) + np.abs(yp)
    valid = denom > 0
    smape = float(np.mean((2.0 * np.abs(err[valid])) / denom[valid]) * 100.0) if np.any(valid) else 0.0

    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "smape": round(smape, 2),
    }
