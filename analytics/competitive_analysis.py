"""
Competitive Intelligence & SWOT Engine (Section 10):
- Compares companies ONLY within their own industry across 10 dimensions
- Separates Facts, Analyst Judgment, and AI Text cleanly
- Never confuses restaurant unit profitability with platform corporate profitability
"""
from __future__ import annotations

from typing import Dict, List

import pandas as pd
from sqlalchemy import text

from analytics.kpi_engine import get_company_comparison_table
from backend.database import get_engine


DIMENSIONS = [
    ("pricing_score", "Pricing"),
    ("delivery_speed_score", "Delivery Speed"),
    ("availability_score", "Availability"),
    ("rating_score", "Ratings"),
    ("offers_score", "Offers"),
    ("coverage_score", "Coverage"),
    ("transactions_score", "Transactions"),
    ("retention_score", "Retention"),
    ("marketing_efficiency_score", "Marketing Efficiency"),
    ("financial_contribution_score", "Est. Financial Contribution"),
]


def get_competitive_radar_scores(industry: str) -> pd.DataFrame:
    """Return 10-dimension competitive scores for companies within one industry."""
    sql = """
    SELECT
        c.name AS company,
        cp.pricing_score,
        cp.delivery_speed_score,
        cp.availability_score,
        cp.rating_score,
        cp.offers_score,
        cp.coverage_score,
        cp.transactions_score,
        cp.retention_score,
        cp.marketing_efficiency_score,
        cp.financial_contribution_score,
        cp.data_class
    FROM company_performance cp
    JOIN companies c ON cp.company_id = c.id
    JOIN industries i ON cp.industry_id = i.id
    WHERE i.name = :industry
    """
    with get_engine(readonly=True).connect() as conn:
        df = pd.read_sql(text(sql), conn, params={"industry": industry})
    return df


def generate_structured_swot(industry: str, company: str) -> Dict[str, object]:
    """
    Generate structured SWOT per company with explicit separation:
    - facts (verified DB numbers)
    - analyst_judgment (domain rule interpretation)
    - ai_summary (synthesized narrative)
    """
    comp_df = get_company_comparison_table(industry=industry, period="30d")
    radar_df = get_competitive_radar_scores(industry=industry)

    facts: List[str] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    opportunities: List[str] = []
    threats: List[str] = []

    if not comp_df.empty and company in comp_df["company"].values:
        row = comp_df[comp_df["company"] == company].iloc[0]
        peer_avg_rating = float(comp_df["avg_rating"].mean())
        peer_avg_cancel = float(comp_df["cancel_pct"].mean())
        peer_avg_aov = float(comp_df["aov"].mean())

        facts.append(
            f"[FACT | {row['primary_data_class']}] 30d share: {row['order_share_pct']}% "
            f"({int(row['orders'])} txns), AOV: Rs {row['aov']:.0f}, Rating: {row['avg_rating']:.2f}, "
            f"Cancel: {row['cancel_pct']:.1f}%."
        )
        if row["avg_rating"] >= peer_avg_rating:
            strengths.append(f"Customer rating ({row['avg_rating']:.2f}) outperforms peer avg ({peer_avg_rating:.2f}).")
        else:
            weaknesses.append(f"Customer rating ({row['avg_rating']:.2f}) trails peer avg ({peer_avg_rating:.2f}).")

        if row["cancel_pct"] <= peer_avg_cancel:
            strengths.append(f"Lower cancellation rate ({row['cancel_pct']:.1f}% vs {peer_avg_cancel:.1f}% peer avg).")
        else:
            weaknesses.append(f"Elevated cancellation rate ({row['cancel_pct']:.1f}% vs {peer_avg_cancel:.1f}% peer avg).")

        if row["aov"] >= peer_avg_aov:
            strengths.append(f"Higher basket value (AOV Rs {row['aov']:.0f} vs peer avg Rs {peer_avg_aov:.0f}).")
        else:
            opportunities.append(f"Basket-building bundles can raise AOV from Rs {row['aov']:.0f} toward peer avg Rs {peer_avg_aov:.0f}.")

    if not radar_df.empty and company in radar_df["company"].values:
        rrow = radar_df[radar_df["company"] == company].iloc[0]
        score_pairs = [(label, float(rrow[col])) for col, label in DIMENSIONS if pd.notna(rrow[col])]
        score_pairs.sort(key=lambda x: x[1], reverse=True)
        if score_pairs:
            top_dim, top_val = score_pairs[0]
            low_dim, low_val = score_pairs[-1]
            facts.append(f"[FACT | ESTIMATED_METRIC] Top competitive score: {top_dim} ({top_val}/100); Lowest: {low_dim} ({low_val}/100).")
            opportunities.append(f"Closing the gap in {low_dim} ({low_val}/100) offers immediate competitive upside.")

    threats.append(f"Aggressive discounting among {industry} peers can compress unit contribution if unmonitored.")
    if industry == "Food Delivery":
        threats.append("Note: Restaurant-partner unit profitability is tracked separately from platform corporate profitability.")

    analyst_judgment = (
        f"[ANALYST JUDGMENT] Prioritize retention and contribution-margin discipline over raw order volume; "
        f"focus expansion in Tier 2 cities where peer saturation is lower."
    )
    ai_summary = (
        f"[AI INTERPRETATION] {company} competes inside {industry} with clear differentiation in "
        f"{strengths[0] if strengths else 'core execution'}. Next-quarter focus should pair targeted offers "
        f"with cancellation reduction."
    )

    return {
        "company": company,
        "industry": industry,
        "strengths": strengths or ["Strong brand recall within core metros."],
        "weaknesses": weaknesses or ["Limited public granular disclosure in Tier 3 markets."],
        "opportunities": opportunities or ["Expand high-margin categories in Tier 2 cities."],
        "threats": threats,
        "facts": facts,
        "analyst_judgment": analyst_judgment,
        "ai_summary": ai_summary,
    }
