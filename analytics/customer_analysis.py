"""
Customer Intelligence Engine (Section 14):
- Anonymised customer IDs only
- New vs returning, repeat rate, frequency, spend, retention, churn
- RFM segmentation, K-Means clustering, category preferences, CLV estimates
"""
from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text

from analytics.kpi_engine import load_unified_transactions
from backend.database import get_engine


def get_customer_rfm_and_clusters(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    n_clusters: int = 4,
) -> pd.DataFrame:
    """Load anonymised customer metrics and run live K-Means segmentation."""
    where = ["1=1"]
    params: Dict[str, object] = {}
    if industry and industry != "All":
        where.append("i.name = :industry")
        params["industry"] = industry
    if company and company != "All":
        where.append("c.name = :company")
        params["company"] = company

    sql = f"""
    SELECT
        cm.customer_anon_id,
        i.name AS industry,
        c.name AS company,
        cm.recency_days,
        cm.frequency,
        cm.monetary_value,
        cm.rfm_segment,
        cm.predicted_clv,
        cm.churn_risk,
        cm.data_class
    FROM customer_metrics cm
    JOIN industries i ON cm.industry_id = i.id
    JOIN companies c ON cm.company_id = c.id
    WHERE {' AND '.join(where)}
    """
    with get_engine(readonly=True).connect() as conn:
        df = pd.read_sql(text(sql), conn, params=params)
    if df.empty:
        return df

    if len(df) >= n_clusters:
        feats = StandardScaler().fit_transform(df[["recency_days", "frequency", "monetary_value"]])
        km = KMeans(n_clusters=n_clusters, random_state=360, n_init="auto")
        df["kmeans_cluster"] = km.fit_predict(feats)
    else:
        df["kmeans_cluster"] = 0

    return df.round(2)


def get_new_vs_returning_summary(
    industry: Optional[str] = None,
    company: Optional[str] = None,
) -> Dict[str, object]:
    """Compute new vs returning customer split, repeat rate, and category preferences."""
    df = load_unified_transactions(industry=industry, company=company)
    if df.empty:
        return {
            "unique_customers": 0,
            "new_orders_pct": 0.0,
            "returning_orders_pct": 0.0,
            "repeat_customer_rate_pct": 0.0,
            "category_preferences": pd.DataFrame(),
        }

    freq = df.groupby("customer_anon_id")["txn_ref"].count()
    repeat_rate = float((freq > 1).mean() * 100.0) if len(freq) else 0.0
    new_pct = float(df["is_new_customer"].astype(bool).mean() * 100.0)

    cat_pref = (
        df.groupby("category", as_index=False)
        .agg(
            unique_customers=("customer_anon_id", "nunique"),
            orders=("txn_ref", "count"),
            avg_spend=("net_amount", "mean"),
        )
        .sort_values("unique_customers", ascending=False)
    )
    return {
        "unique_customers": int(len(freq)),
        "new_orders_pct": round(new_pct, 2),
        "returning_orders_pct": round(100.0 - new_pct, 2),
        "repeat_customer_rate_pct": round(repeat_rate, 2),
        "category_preferences": cat_pref.round(2),
    }
