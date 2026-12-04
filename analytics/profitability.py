"""
Profitability Intelligence Engine (Section 12):
- Gross & net revenue, AOV, gross margin, contribution margin, marketing ROI, cost per order
- Restaurant contribution = revenue - food cost - packaging - platform fees - promotions - other variable costs
- Every figure tagged actual, estimated, or assumed
"""
from __future__ import annotations

from typing import Dict, Optional

import pandas as pd
from sqlalchemy import text

from backend.database import get_engine


def compute_restaurant_contribution(
    revenue: float,
    food_cost: float,
    packaging: float,
    platform_fees: float,
    promotions: float,
    other_variable_costs: float,
) -> float:
    """Exact formula from Section 12."""
    return round(
        revenue - food_cost - packaging - platform_fees - promotions - other_variable_costs,
        2,
    )


def get_profitability_overview(
    industry: Optional[str] = None,
    company: Optional[str] = None,
) -> pd.DataFrame:
    """Return profitability snapshots and cost structure tagged actual/estimated/assumed."""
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
        i.name AS industry,
        c.name AS company,
        ps.gross_revenue,
        ps.net_revenue,
        ps.gross_margin_pct,
        ps.contribution_margin,
        ps.contribution_margin_pct,
        ps.marketing_roi,
        ps.cost_per_order,
        ps.tag_status,
        ps.data_class,
        cr.cost_scope,
        cr.cogs_or_food_cost,
        cr.packaging_cost,
        cr.platform_fee,
        cr.promo_discount_cost,
        cr.delivery_logistics_cost,
        cr.other_variable_cost
    FROM profitability_snapshots ps
    JOIN companies c ON ps.company_id = c.id
    JOIN industries i ON c.industry_id = i.id
    LEFT JOIN cost_records cr ON cr.company_id = c.id
    WHERE {' AND '.join(where)}
    ORDER BY ps.net_revenue DESC
    """
    with get_engine(readonly=True).connect() as conn:
        df = pd.read_sql(text(sql), conn, params=params)
    return df.round(2)


def get_waterfall_components(company: str) -> pd.DataFrame:
    """Return waterfall breakdown for a company's unit contribution."""
    df = get_profitability_overview(company=company)
    if df.empty:
        return pd.DataFrame()
    r = df.iloc[0]
    if r["industry"] == "Food Delivery":
        contrib = compute_restaurant_contribution(
            revenue=float(r["net_revenue"]),
            food_cost=float(r["cogs_or_food_cost"] or 0),
            packaging=float(r["packaging_cost"] or 0),
            platform_fees=float(r["platform_fee"] or 0),
            promotions=float(r["promo_discount_cost"] or 0),
            other_variable_costs=float(r["other_variable_cost"] or 0) + float(r["delivery_logistics_cost"] or 0),
        )
    else:
        contrib = float(r["contribution_margin"])

    rows = [
        {"step": "Net Revenue", "amount": float(r["net_revenue"]), "measure": "absolute", "tag": r["tag_status"]},
        {"step": "Food / COGS", "amount": -float(r["cogs_or_food_cost"] or 0), "measure": "relative", "tag": r["tag_status"]},
        {"step": "Packaging", "amount": -float(r["packaging_cost"] or 0), "measure": "relative", "tag": r["tag_status"]},
        {"step": "Platform Fees", "amount": -float(r["platform_fee"] or 0), "measure": "relative", "tag": r["tag_status"]},
        {"step": "Promotions", "amount": -float(r["promo_discount_cost"] or 0), "measure": "relative", "tag": r["tag_status"]},
        {"step": "Logistics & Other", "amount": -(float(r["delivery_logistics_cost"] or 0) + float(r["other_variable_cost"] or 0)), "measure": "relative", "tag": r["tag_status"]},
        {"step": "Contribution Margin", "amount": contrib, "measure": "total", "tag": r["tag_status"]},
    ]
    return pd.DataFrame(rows)
