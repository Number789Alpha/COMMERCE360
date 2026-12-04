"""
Category Intelligence Engine (Section 4):
- Hierarchy: Industry -> Category -> Subcategory
- Configurable Category Demand Index (0-100):
  min-max scored blend of order share (35%), growth rate (25%),
  repeat rate (20%), rating (10%), margin (10%).
"""
from __future__ import annotations

from datetime import date
from typing import Dict, Optional

import numpy as np
import pandas as pd

import config
from analytics.kpi_engine import load_unified_transactions, resolve_period_dates


def _min_max_score(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    s_min = float(series.min())
    s_max = float(series.max())
    if np.isclose(s_max, s_min):
        return pd.Series(50.0, index=series.index)
    return ((series - s_min) / (s_max - s_min)) * 100.0


def compute_category_demand_index(
    df: pd.DataFrame,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """
    Compute Category Demand Index (0-100) on a DataFrame with columns:
    order_share_pct, growth_rate_pct, repeat_rate_pct, avg_rating, contribution_margin_pct.
    """
    if df.empty:
        return df

    w = dict(weights or config.CDI_WEIGHTS)
    w_sum = sum(w.values()) or 1.0
    w = {k: v / w_sum for k, v in w.items()}

    out = df.copy()
    s_share = _min_max_score(out["order_share_pct"])
    s_growth = _min_max_score(out["growth_rate_pct"])
    s_repeat = _min_max_score(out["repeat_rate_pct"])
    s_rating = _min_max_score(out["avg_rating"])
    s_margin = _min_max_score(out["contribution_margin_pct"])

    out["demand_index"] = (
        w["order_share"] * s_share
        + w["growth_rate"] * s_growth
        + w["repeat_rate"] * s_repeat
        + w["rating"] * s_rating
        + w["margin"] * s_margin
    ).round(1)
    return out


def get_category_intelligence(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    period: str = "30d",
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Compute category-level metrics and Category Demand Index (0-100)."""
    cur_s, cur_e, prev_s, prev_e = resolve_period_dates(period)
    df_all = load_unified_transactions(
        industry=industry,
        company=company,
        state_name=state_name,
        start_date=prev_s,
        end_date=cur_e,
    )
    if df_all.empty:
        return pd.DataFrame()

    cur = df_all[(df_all["txn_date"] >= cur_s) & (df_all["txn_date"] <= cur_e)]
    prev = df_all[(df_all["txn_date"] >= prev_s) & (df_all["txn_date"] <= prev_e)]
    if cur.empty:
        return pd.DataFrame()

    prev_rev = prev.groupby(["industry", "category"])["net_amount"].sum().to_dict()
    total_orders = len(cur)

    rows = []
    for (ind_name, cat_name), grp in cur.groupby(["industry", "category"]):
        orders = int(len(grp))
        rev = float(grp["net_amount"].sum())
        gross = float(grp["gross_amount"].sum())
        disc = float(grp["discount_amount"].sum())
        aov = rev / orders if orders else 0.0
        share = (orders / total_orders) * 100.0 if total_orders else 0.0
        p_rev = float(prev_rev.get((ind_name, cat_name), 0.0))
        growth = ((rev - p_rev) / p_rev) * 100.0 if p_rev > 0 else 12.0
        cust_freq = grp["customer_anon_id"].value_counts()
        repeat_pct = float((cust_freq > 1).mean() * 100.0) if len(cust_freq) else 0.0
        rating = float(grp["rating"].dropna().mean()) if not grp["rating"].dropna().empty else 4.2
        cr_pct = float(((grp["is_cancelled"].astype(bool)) | (grp["is_returned"].astype(bool))).mean() * 100.0)
        # Estimated contribution margin % (net after discount & fulfillment/COGS assumptions)
        est_margin_pct = max(4.0, round(24.0 - (disc / max(1.0, gross)) * 45.0 - cr_pct * 0.4, 2))
        rows.append(
            {
                "industry": ind_name,
                "category": cat_name,
                "total_orders": orders,
                "revenue": round(rev, 2),
                "order_share_pct": round(share, 2),
                "aov": round(aov, 2),
                "growth_rate_pct": round(growth, 2),
                "repeat_rate_pct": round(repeat_pct, 2),
                "avg_rating": round(rating, 2),
                "return_cancel_rate_pct": round(cr_pct, 2),
                "contribution_margin_pct": est_margin_pct,
                "data_class": grp["data_class"].mode().iloc[0] if not grp["data_class"].mode().empty else "SYNTHETIC_DATA",
            }
        )

    out = pd.DataFrame(rows)
    out = compute_category_demand_index(out, weights=weights)
    return out.sort_values("demand_index", ascending=False).reset_index(drop=True)


def get_subcategory_drilldown(
    industry: str,
    category: str,
    company: Optional[str] = None,
    period: str = "30d",
) -> pd.DataFrame:
    """Drill down from Category -> Subcategory."""
    cur_s, cur_e, _, _ = resolve_period_dates(period)
    df = load_unified_transactions(
        industry=industry,
        company=company,
        category=category,
        start_date=cur_s,
        end_date=cur_e,
    )
    if df.empty:
        return pd.DataFrame()
    grp = (
        df.groupby("subcategory", as_index=False)
        .agg(
            orders=("txn_ref", "count"),
            revenue=("net_amount", "sum"),
            aov=("net_amount", "mean"),
            avg_rating=("rating", "mean"),
        )
        .sort_values("orders", ascending=False)
    )
    return grp.round(2)
