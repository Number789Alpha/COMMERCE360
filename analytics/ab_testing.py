"""
A/B Testing Laboratory Engine (Section 13):
- Sample size & duration planning
- Two-proportion z-test (conversion rate) & Welch's t-test (contribution per customer / AOV)
- Confidence intervals, p-values, practical significance, incremental impact
- Winner decided by primary metric (contribution per customer), NOT raw order count
"""
from __future__ import annotations

import math
from typing import Dict, Optional

import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy import text

from backend.database import get_engine


def calculate_required_sample_size(
    baseline_rate: float,
    mde_relative: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> int:
    """Two-proportion sample size per variant."""
    p1 = max(0.001, min(0.999, baseline_rate))
    p2 = max(0.001, min(0.999, p1 * (1.0 + mde_relative)))
    if np.isclose(p1, p2):
        return 10000
    z_alpha = stats.norm.ppf(1.0 - alpha / 2.0)
    z_beta = stats.norm.ppf(power)
    p_bar = (p1 + p2) / 2.0
    num = (z_alpha * math.sqrt(2 * p_bar * (1 - p_bar)) + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    den = (p2 - p1) ** 2
    return int(math.ceil(num / den))


def two_proportion_z_test(
    conv_a: int,
    n_a: int,
    conv_b: int,
    n_b: int,
    alpha: float = 0.05,
) -> Dict[str, float]:
    """Two-proportion z-test with Wald confidence interval for difference (p_b - p_a)."""
    if n_a <= 0 or n_b <= 0:
        return {"p_a": 0.0, "p_b": 0.0, "diff": 0.0, "z_stat": 0.0, "p_value": 1.0, "ci_low": 0.0, "ci_high": 0.0}
    p_a = conv_a / n_a
    p_b = conv_b / n_b
    p_pool = (conv_a + conv_b) / (n_a + n_b)
    se_pool = math.sqrt(max(1e-12, p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b)))
    z_stat = (p_b - p_a) / se_pool
    p_val = float(2 * (1 - stats.norm.cdf(abs(z_stat))))

    se_unpooled = math.sqrt(max(1e-12, (p_a * (1 - p_a) / n_a) + (p_b * (1 - p_b) / n_b)))
    z_crit = stats.norm.ppf(1 - alpha / 2.0)
    diff = p_b - p_a
    return {
        "p_a": round(p_a, 4),
        "p_b": round(p_b, 4),
        "diff": round(diff, 4),
        "z_stat": round(float(z_stat), 4),
        "p_value": round(p_val, 6),
        "ci_low": round(diff - z_crit * se_unpooled, 4),
        "ci_high": round(diff + z_crit * se_unpooled, 4),
    }


def welch_t_test(
    values_a: np.ndarray,
    values_b: np.ndarray,
    alpha: float = 0.05,
) -> Dict[str, float]:
    """Welch's two-sample t-test on continuous primary metric (e.g. contribution per customer)."""
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    if len(a) < 2 or len(b) < 2:
        return {"mean_a": 0.0, "mean_b": 0.0, "diff": 0.0, "t_stat": 0.0, "p_value": 1.0, "ci_low": 0.0, "ci_high": 0.0}

    mean_a, mean_b = float(np.mean(a)), float(np.mean(b))
    se_a = float(np.std(a, ddof=1) / math.sqrt(len(a)))
    se_b = float(np.std(b, ddof=1) / math.sqrt(len(b)))
    diff = mean_b - mean_a
    t_stat, p_val = stats.ttest_ind(b, a, equal_var=False)
    se = math.sqrt(se_a ** 2 + se_b ** 2)
    t_crit = stats.t.ppf(1 - alpha / 2.0, df=max(1, len(a) + len(b) - 2))
    return {
        "mean_a": round(mean_a, 2),
        "mean_b": round(mean_b, 2),
        "se_a": round(se_a, 3),
        "se_b": round(se_b, 3),
        "diff": round(diff, 2),
        "t_stat": round(float(t_stat), 4),
        "p_value": round(float(p_val), 6),
        "ci_low": round(diff - t_crit * se, 2),
        "ci_high": round(diff + t_crit * se, 2),
    }


def list_experiments() -> pd.DataFrame:
    """Return all configured A/B experiments."""
    sql = """
    SELECT e.id, e.name, i.name AS industry, c.name AS company,
           e.hypothesis, e.primary_metric, e.status, e.start_date,
           e.planned_days, e.alpha, e.power, e.data_class
    FROM experiments e
    JOIN industries i ON e.industry_id = i.id
    JOIN companies c ON e.company_id = c.id
    ORDER BY e.id
    """
    with get_engine(readonly=True).connect() as conn:
        return pd.read_sql(text(sql), conn)


def analyze_experiment(experiment_id: int, practical_min_lift: float = 2.0) -> Dict[str, object]:
    """
    Analyze an experiment from DB events.
    Winner is decided strictly by the primary metric (contribution_per_customer),
    never raw order count.
    """
    sql_exp = "SELECT * FROM experiments WHERE id = :eid"
    sql_ev = """
    SELECT ev.variant_name, ev.is_control, ee.converted, ee.order_value, ee.contribution_value
    FROM experiment_events ee
    JOIN experiment_variants ev ON ee.variant_id = ev.id
    WHERE ee.experiment_id = :eid
    """
    with get_engine(readonly=True).connect() as conn:
        exp_df = pd.read_sql(text(sql_exp), conn, params={"eid": experiment_id})
        ev_df = pd.read_sql(text(sql_ev), conn, params={"eid": experiment_id})

    if exp_df.empty or ev_df.empty:
        return {"error": "Experiment or events not found."}

    exp = exp_df.iloc[0]
    ctrl_df = ev_df[ev_df["is_control"].astype(bool)]
    var_df = ev_df[~ev_df["is_control"].astype(bool)]
    if ctrl_df.empty or var_df.empty:
        return {"error": "Both control and treatment variants are required."}

    ctrl_name = str(ctrl_df["variant_name"].iloc[0])
    var_name = str(var_df["variant_name"].iloc[0])
    alpha = float(exp["alpha"])

    z_res = two_proportion_z_test(
        conv_a=int(ctrl_df["converted"].astype(bool).sum()),
        n_a=len(ctrl_df),
        conv_b=int(var_df["converted"].astype(bool).sum()),
        n_b=len(var_df),
        alpha=alpha,
    )
    t_res = welch_t_test(
        values_a=ctrl_df["contribution_value"].to_numpy(),
        values_b=var_df["contribution_value"].to_numpy(),
        alpha=alpha,
    )

    is_sig = t_res["p_value"] < alpha
    practically_sig = abs(t_res["diff"]) >= practical_min_lift

    if is_sig and t_res["diff"] > 0:
        winner = var_name
    elif is_sig and t_res["diff"] < 0:
        winner = ctrl_name
    else:
        winner = "No Statistically Significant Winner (Keep Control)"

    incremental_monthly_impact = round(t_res["diff"] * (len(ctrl_df) + len(var_df)) * 2.0, 2)

    return {
        "experiment_id": int(experiment_id),
        "name": exp["name"],
        "hypothesis": exp["hypothesis"],
        "primary_metric": exp["primary_metric"],
        "control_name": ctrl_name,
        "variant_name": var_name,
        "n_control": int(len(ctrl_df)),
        "n_variant": int(len(var_df)),
        "conversion_test": z_res,
        "primary_metric_test": t_res,
        "is_statistically_significant": bool(is_sig),
        "is_practically_significant": bool(practically_sig),
        "winner": winner,
        "estimated_monthly_incremental_contribution": incremental_monthly_impact,
        "data_class": exp["data_class"],
    }
