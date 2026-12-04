"""KPI engine, Category Demand Index, Geography coverage flags, and Profitability tests."""
from __future__ import annotations

import pandas as pd

from analytics.category_analysis import compute_category_demand_index, get_category_intelligence
from analytics.geographic_analysis import get_dominant_platform_by_state, get_state_intelligence, to_geojson_state_name
from analytics.kpi_engine import compute_kpi_summary, get_company_comparison_table
from analytics.profitability import compute_restaurant_contribution


def test_cdi_bounds_and_ranking():
    df = pd.DataFrame(
        [
            {"category": "A", "order_share_pct": 40.0, "growth_rate_pct": 20.0, "repeat_rate_pct": 55.0, "avg_rating": 4.6, "contribution_margin_pct": 25.0},
            {"category": "B", "order_share_pct": 10.0, "growth_rate_pct": 2.0, "repeat_rate_pct": 20.0, "avg_rating": 3.8, "contribution_margin_pct": 12.0},
        ]
    )
    out = compute_category_demand_index(df)
    assert out.loc[0, "demand_index"] == 100.0
    assert out.loc[1, "demand_index"] == 0.0


def test_kpi_summary_and_within_industry_comparison():
    kpi = compute_kpi_summary(industry="Food Delivery", period="30d")
    assert kpi["total_orders"] > 0
    assert kpi["revenue"] > 0

    comp_df = get_company_comparison_table(industry="Food Delivery", period="30d")
    assert set(comp_df["company"]).issubset({"Zomato", "Swiggy", "magicpin", "EatSure", "Domino's India", "Pizza Hut India"})


def test_geographic_low_coverage_flags():
    st_df = get_state_intelligence(period="6m", min_sample_size=30)
    assert len(st_df) == 36
    assert st_df["is_low_coverage"].any()  # Low-sample UTs flagged

    dom_df = get_dominant_platform_by_state(industry="Food Delivery", period="6m")
    assert len(dom_df) == 36
    assert "dominant_company" in dom_df.columns
    assert "dominant_share_pct" in dom_df.columns
    assert to_geojson_state_name("Jammu and Kashmir") == "Jammu & Kashmir"
    assert to_geojson_state_name("Andaman and Nicobar Islands") == "Andaman & Nicobar"


def test_category_intelligence_and_profitability_formula():
    cats = get_category_intelligence(industry="Quick Commerce", period="30d")
    assert not cats.empty
    assert (cats["demand_index"] >= 0).all() and (cats["demand_index"] <= 100).all()

    contrib = compute_restaurant_contribution(
        revenue=500.0, food_cost=200.0, packaging=20.0, platform_fees=100.0, promotions=30.0, other_variable_costs=15.0
    )
    assert contrib == 135.0
