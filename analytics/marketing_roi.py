"""
Marketing Intelligence Engine (Section 11):
Spend, CAC, conversion rate, CTR, ROAS, attributed revenue,
incremental revenue (kept separate), repeat rate, and campaign profitability.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from sqlalchemy import text

from backend.database import get_engine


def get_marketing_performance(
    industry: Optional[str] = None,
    company: Optional[str] = None,
) -> pd.DataFrame:
    """Aggregate campaign performance metrics, separating attributed vs incremental revenue."""
    where = ["1=1"]
    params: dict[str, object] = {}
    if industry and industry != "All":
        where.append("i.name = :industry")
        params["industry"] = industry
    if company and company != "All":
        where.append("c.name = :company")
        params["company"] = company

    sql = f"""
    SELECT
        i.name AS industry,
        c.name AS company,
        mc.campaign_name,
        mc.channel,
        SUM(cm.impressions) AS impressions,
        SUM(cm.clicks) AS clicks,
        SUM(cm.conversions) AS conversions,
        SUM(cm.spend) AS spend,
        SUM(cm.attributed_revenue) AS attributed_revenue,
        SUM(cm.incremental_revenue) AS incremental_revenue,
        SUM(cm.new_customers) AS new_customers,
        SUM(cm.repeat_orders) AS repeat_orders,
        MAX(cm.data_class) AS data_class
    FROM campaign_metrics cm
    JOIN marketing_campaigns mc ON cm.campaign_id = mc.id
    JOIN companies c ON mc.company_id = c.id
    JOIN industries i ON c.industry_id = i.id
    WHERE {' AND '.join(where)}
    GROUP BY i.name, c.name, mc.campaign_name, mc.channel
    ORDER BY spend DESC
    """
    with get_engine(readonly=True).connect() as conn:
        df = pd.read_sql(text(sql), conn, params=params)
    if df.empty:
        return df

    df["ctr_pct"] = np.where(df["impressions"] > 0, (df["clicks"] / df["impressions"]) * 100.0, 0.0)
    df["conversion_rate_pct"] = np.where(df["clicks"] > 0, (df["conversions"] / df["clicks"]) * 100.0, 0.0)
    df["cac"] = np.where(df["new_customers"] > 0, df["spend"] / df["new_customers"], 0.0)
    df["roas_attributed"] = np.where(df["spend"] > 0, df["attributed_revenue"] / df["spend"], 0.0)
    df["roas_incremental"] = np.where(df["spend"] > 0, df["incremental_revenue"] / df["spend"], 0.0)
    df["repeat_share_pct"] = np.where(
        (df["new_customers"] + df["repeat_orders"]) > 0,
        (df["repeat_orders"] / (df["new_customers"] + df["repeat_orders"])) * 100.0,
        0.0,
    )
    # Assumed 22% contribution margin on incremental revenue minus ad spend
    df["campaign_profit"] = (df["incremental_revenue"] * 0.22) - df["spend"]
    return df.round(2)
