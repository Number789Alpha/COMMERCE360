"""
Core SQL-backed KPI & Historical Analytics engine for Commerce360.
Streamlit pages call these functions and never embed raw SQL.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
from sqlalchemy import text

import config
from backend.database import get_engine


def resolve_period_dates(
    period: str = "30d",
    custom_start: Optional[date] = None,
    custom_end: Optional[date] = None,
) -> Tuple[date, date, date, date]:
    """Return (cur_start, cur_end, prev_start, prev_end) for 7d/30d/3m/6m/1y/3y/custom."""
    end_d = custom_end or date.today()
    mapping = {
        "7d": 7,
        "30d": 30,
        "3m": 90,
        "6m": 180,
        "1y": 365,
        "3y": 1095,
    }
    if period == "custom" and custom_start:
        cur_start = custom_start
    else:
        days = mapping.get(period, 30)
        cur_start = end_d - timedelta(days=days - 1)
    span = max(1, (end_d - cur_start).days + 1)
    prev_end = cur_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span - 1)
    return cur_start, end_d, prev_start, prev_end


def load_unified_transactions(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    city_name: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    readonly: bool = True,
) -> pd.DataFrame:
    """
    Load unified transaction rows across orders (Food Delivery, Quick Commerce, E-Commerce)
    and rides (Mobility) with shared dimensions.
    """
    eng = get_engine(readonly=readonly)
    where_ord = ["1=1"]
    where_ride = ["1=1"]
    params: Dict[str, object] = {}

    if industry and industry != "All":
        where_ord.append("i.name = :industry")
        where_ride.append("'Mobility' = :industry")
        params["industry"] = industry
    if company and company != "All":
        where_ord.append("c.name = :company")
        where_ride.append("c.name = :company")
        params["company"] = company
    if state_name and state_name != "All":
        where_ord.append("l.state_name = :state_name")
        where_ride.append("l.state_name = :state_name")
        params["state_name"] = state_name
    if city_name and city_name != "All":
        where_ord.append("l.city_name = :city_name")
        where_ride.append("l.city_name = :city_name")
        params["city_name"] = city_name
    if category and category != "All":
        where_ord.append("cat.name = :category")
        where_ride.append("cat.name = :category")
        params["category"] = category
    if start_date:
        where_ord.append("o.order_date >= :start_date")
        where_ride.append("r.ride_date >= :start_date")
        params["start_date"] = start_date
    if end_date:
        where_ord.append("o.order_date <= :end_date")
        where_ride.append("r.ride_date <= :end_date")
        params["end_date"] = end_date

    sql = f"""
    SELECT
        o.order_ref AS txn_ref,
        i.name AS industry,
        c.name AS company,
        cat.name AS category,
        COALESCE(sub.name, 'General') AS subcategory,
        l.state_name AS state_name,
        l.state_code AS state_code,
        l.location_type AS location_type,
        l.region AS region,
        l.city_name AS city_name,
        o.customer_anon_id AS customer_anon_id,
        o.order_date AS txn_date,
        o.order_timestamp AS txn_timestamp,
        o.gross_amount AS gross_amount,
        o.discount_amount AS discount_amount,
        o.net_amount AS net_amount,
        o.order_status AS status,
        o.is_cancelled AS is_cancelled,
        o.is_returned AS is_returned,
        o.rating AS rating,
        o.delivery_minutes AS eta_minutes,
        o.is_new_customer AS is_new_customer,
        o.data_class AS data_class
    FROM orders o
    JOIN industries i ON o.industry_id = i.id
    JOIN companies c ON o.company_id = c.id
    JOIN categories cat ON o.category_id = cat.id
    LEFT JOIN subcategories sub ON o.subcategory_id = sub.id
    JOIN locations l ON o.location_id = l.id
    WHERE {' AND '.join(where_ord)}

    UNION ALL

    SELECT
        r.ride_ref AS txn_ref,
        'Mobility' AS industry,
        c.name AS company,
        cat.name AS category,
        'Standard' AS subcategory,
        l.state_name AS state_name,
        l.state_code AS state_code,
        l.location_type AS location_type,
        l.region AS region,
        l.city_name AS city_name,
        r.customer_anon_id AS customer_anon_id,
        r.ride_date AS txn_date,
        r.ride_timestamp AS txn_timestamp,
        r.fare_amount AS gross_amount,
        r.discount_amount AS discount_amount,
        r.net_fare AS net_amount,
        r.ride_status AS status,
        r.is_cancelled AS is_cancelled,
        0 AS is_returned,
        r.rating AS rating,
        r.duration_minutes AS eta_minutes,
        0 AS is_new_customer,
        r.data_class AS data_class
    FROM rides r
    JOIN companies c ON r.company_id = c.id
    JOIN categories cat ON r.category_id = cat.id
    JOIN locations l ON r.location_id = l.id
    WHERE {' AND '.join(where_ride)}
    """
    with eng.connect() as conn:
        df = pd.read_sql(text(sql), conn, params=params)
    if not df.empty:
        df["txn_date"] = pd.to_datetime(df["txn_date"]).dt.date
        df["txn_timestamp"] = pd.to_datetime(df["txn_timestamp"])
    return df


def compute_kpi_summary(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    city_name: Optional[str] = None,
    category: Optional[str] = None,
    period: str = "30d",
    custom_start: Optional[date] = None,
    custom_end: Optional[date] = None,
) -> Dict[str, object]:
    """Compute the 6 core KPIs with period-over-period deltas and daily sparkline data."""
    cur_s, cur_e, prev_s, prev_e = resolve_period_dates(period, custom_start, custom_end)
    df_all = load_unified_transactions(
        industry=industry,
        company=company,
        state_name=state_name,
        city_name=city_name,
        category=category,
        start_date=prev_s,
        end_date=cur_e,
    )
    if df_all.empty:
        return {
            "total_orders": 0,
            "revenue": 0.0,
            "aov": 0.0,
            "growth_pct": 0.0,
            "avg_rating": 0.0,
            "cancel_return_pct": 0.0,
            "repeat_rate_pct": 0.0,
            "deltas": {"orders": 0.0, "revenue": 0.0, "aov": 0.0, "rating": 0.0, "cancel_return": 0.0},
            "sparkline": pd.DataFrame(columns=["txn_date", "orders", "revenue"]),
            "data_classes": [],
            "period_label": f"{cur_s} to {cur_e}",
        }

    cur_df = df_all[(df_all["txn_date"] >= cur_s) & (df_all["txn_date"] <= cur_e)]
    prev_df = df_all[(df_all["txn_date"] >= prev_s) & (df_all["txn_date"] <= prev_e)]

    def _agg(d: pd.DataFrame) -> Dict[str, float]:
        if d.empty:
            return {"orders": 0.0, "rev": 0.0, "aov": 0.0, "rating": 0.0, "cr": 0.0, "repeat": 0.0}
        orders = float(len(d))
        rev = float(d["net_amount"].sum())
        aov = rev / orders if orders else 0.0
        rating = float(d["rating"].dropna().mean()) if not d["rating"].dropna().empty else 0.0
        cr = float(((d["is_cancelled"].astype(bool)) | (d["is_returned"].astype(bool))).mean() * 100.0)
        cust_counts = d["customer_anon_id"].value_counts()
        repeat = float((cust_counts > 1).mean() * 100.0) if len(cust_counts) else 0.0
        return {"orders": orders, "rev": rev, "aov": aov, "rating": rating, "cr": cr, "repeat": repeat}

    c_m = _agg(cur_df)
    p_m = _agg(prev_df)

    def _pct_delta(cur_v: float, prev_v: float) -> float:
        if prev_v <= 0:
            return 0.0
        return round(((cur_v - prev_v) / prev_v) * 100.0, 2)

    spark = (
        cur_df.groupby("txn_date", as_index=False)
        .agg(orders=("txn_ref", "count"), revenue=("net_amount", "sum"))
        .sort_values("txn_date")
    )

    return {
        "total_orders": int(c_m["orders"]),
        "revenue": round(c_m["rev"], 2),
        "aov": round(c_m["aov"], 2),
        "growth_pct": _pct_delta(c_m["rev"], p_m["rev"]),
        "avg_rating": round(c_m["rating"], 2),
        "cancel_return_pct": round(c_m["cr"], 2),
        "repeat_rate_pct": round(c_m["repeat"], 2),
        "deltas": {
            "orders": _pct_delta(c_m["orders"], p_m["orders"]),
            "revenue": _pct_delta(c_m["rev"], p_m["rev"]),
            "aov": _pct_delta(c_m["aov"], p_m["aov"]),
            "rating": round(c_m["rating"] - p_m["rating"], 2),
            "cancel_return": round(c_m["cr"] - p_m["cr"], 2),
        },
        "sparkline": spark,
        "data_classes": sorted(cur_df["data_class"].dropna().unique().tolist()),
        "period_label": f"{cur_s} to {cur_e}",
    }


def get_historical_trends(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    granularity: str = "daily",
    period: str = "6m",
) -> pd.DataFrame:
    """Aggregate historical snapshots at daily/weekly/monthly/quarterly/yearly granularity with MoM/period growth."""
    cur_s, cur_e, _, _ = resolve_period_dates(period)
    df = load_unified_transactions(industry=industry, company=company, start_date=cur_s, end_date=cur_e)
    if df.empty:
        return pd.DataFrame()

    df["dt"] = pd.to_datetime(df["txn_date"])
    freq_map = {"daily": "D", "weekly": "W", "monthly": "ME", "quarterly": "QE", "yearly": "YE"}
    freq = freq_map.get(granularity.lower(), "D")

    agg = (
        df.set_index("dt")
        .resample(freq)
        .agg(
            orders=("txn_ref", "count"),
            gross_revenue=("gross_amount", "sum"),
            net_revenue=("net_amount", "sum"),
            avg_rating=("rating", "mean"),
            cancel_return_pct=("is_cancelled", lambda s: float(s.astype(bool).mean() * 100.0)),
        )
        .reset_index()
    )
    agg["aov"] = np.where(agg["orders"] > 0, agg["net_revenue"] / agg["orders"], 0.0)
    agg["period_growth_pct"] = agg["net_revenue"].pct_change().fillna(0.0) * 100.0
    agg["rolling_7_orders"] = agg["orders"].rolling(min(7, max(1, len(agg))), min_periods=1).mean()
    return agg


def get_cohort_retention_matrix(
    industry: Optional[str] = None,
    company: Optional[str] = None,
) -> pd.DataFrame:
    """Compute monthly customer cohort retention percentages."""
    df = load_unified_transactions(industry=industry, company=company)
    if df.empty:
        return pd.DataFrame()
    df["order_month"] = pd.to_datetime(df["txn_date"]).dt.to_period("M")
    first_month = df.groupby("customer_anon_id")["order_month"].transform("min")
    df["cohort_month"] = first_month
    df["cohort_index"] = (df["order_month"] - df["cohort_month"]).apply(lambda x: x.n)

    cohort_counts = df.groupby(["cohort_month", "cohort_index"])["customer_anon_id"].nunique().unstack(fill_value=0)
    if cohort_counts.empty or 0 not in cohort_counts.columns:
        return pd.DataFrame()
    retention = cohort_counts.divide(cohort_counts[0], axis=0) * 100.0
    retention.index = retention.index.astype(str)
    return retention.round(1)


def get_company_comparison_table(
    industry: str,
    period: str = "30d",
    state_name: Optional[str] = None,
) -> pd.DataFrame:
    """Compare companies ONLY within the specified industry (Section 3 rule)."""
    cur_s, cur_e, _, _ = resolve_period_dates(period)
    df = load_unified_transactions(industry=industry, state_name=state_name, start_date=cur_s, end_date=cur_e)
    if df.empty:
        return pd.DataFrame()

    grp = (
        df.groupby("company", as_index=False)
        .agg(
            orders=("txn_ref", "count"),
            revenue=("net_amount", "sum"),
            aov=("net_amount", "mean"),
            avg_rating=("rating", "mean"),
            cancel_pct=("is_cancelled", lambda s: float(s.astype(bool).mean() * 100.0)),
            return_pct=("is_returned", lambda s: float(s.astype(bool).mean() * 100.0)),
            avg_eta_min=("eta_minutes", "mean"),
            primary_data_class=("data_class", lambda s: s.mode().iloc[0] if not s.mode().empty else "SYNTHETIC_DATA"),
        )
        .sort_values("revenue", ascending=False)
    )
    total_orders = grp["orders"].sum()
    grp["order_share_pct"] = np.where(total_orders > 0, (grp["orders"] / total_orders) * 100.0, 0.0)
    return grp.round(2)
