"""
AI Commerce360 Analyst - Whitelisted Analytics Query Engine.
NEVER accepts or executes free-form SQL from LLMs; runs only fixed read-only analytics functions.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional

import pandas as pd

from analytics.ab_testing import analyze_experiment, list_experiments
from analytics.category_analysis import get_category_intelligence
from analytics.geographic_analysis import get_city_drilldown, get_state_intelligence
from analytics.kpi_engine import compute_kpi_summary, get_company_comparison_table
from analytics.marketing_roi import get_marketing_performance
from analytics.profitability import get_profitability_overview
from forecasting.demand_forecasting import generate_demand_forecast


def run_whitelisted_query(intent: str, entities: Dict[str, Optional[str]]) -> Dict[str, object]:
    """Dispatch intent to a strictly whitelisted read-only analytics function."""
    industry = entities.get("industry")
    company = entities.get("company")
    state_name = entities.get("state_name")
    city_name = entities.get("city_name")
    period = entities.get("period") or "30d"

    if intent == "compare_companies":
        target_ind = industry or "Food Delivery"
        df = get_company_comparison_table(industry=target_ind, period=period, state_name=state_name)
        return {
            "fn_name": "get_company_comparison_table",
            "industry": target_ind,
            "table": df,
            "chart_type": "bar",
            "x_col": "company",
            "y_col": "revenue",
            "data_classes": df["primary_data_class"].unique().tolist() if not df.empty else ["SYNTHETIC_DATA"],
        }

    if intent == "category_demand":
        df = get_category_intelligence(industry=industry, company=company, state_name=state_name, period=period)
        return {
            "fn_name": "get_category_intelligence",
            "industry": industry or "All Industries",
            "table": df.head(12) if not df.empty else df,
            "chart_type": "bar",
            "x_col": "demand_index",
            "y_col": "category",
            "data_classes": df["data_class"].unique().tolist() if not df.empty else ["SYNTHETIC_DATA"],
        }

    if intent == "geographic_opportunity":
        df = get_state_intelligence(industry=industry, company=company, period=period)
        covered = df[~df["is_low_coverage"]] if not df.empty else df
        if city_name:
            city_df = get_city_drilldown(state_name=state_name, industry=industry, company=company, period=period)
        else:
            city_df = pd.DataFrame()
        return {
            "fn_name": "get_state_intelligence",
            "industry": industry or "All Industries",
            "table": covered.head(12) if not covered.empty else df.head(12),
            "city_table": city_df,
            "chart_type": "bar",
            "x_col": "state_name",
            "y_col": "revenue",
            "data_classes": covered["data_class"].unique().tolist() if not covered.empty else ["SYNTHETIC_DATA"],
        }

    if intent == "return_cancel_analysis":
        target_ind = industry or "E-Commerce"
        df = get_company_comparison_table(industry=target_ind, period=period, state_name=state_name)
        return {
            "fn_name": "get_company_comparison_table[return_cancel]",
            "industry": target_ind,
            "table": df,
            "chart_type": "bar",
            "x_col": "company",
            "y_col": "return_pct" if target_ind == "E-Commerce" else "cancel_pct",
            "data_classes": df["primary_data_class"].unique().tolist() if not df.empty else ["SYNTHETIC_DATA"],
        }

    if intent == "forecast_demand":
        fc = generate_demand_forecast(
            industry=industry,
            company=company,
            state_name=state_name,
            model_name="Regression (Weather + Holidays)",
            horizon_days=30,
        )
        return {
            "fn_name": "generate_demand_forecast",
            "industry": industry or "All Industries",
            "forecast_result": fc,
            "table": fc.get("forecast_df", pd.DataFrame()).head(14) if fc.get("sufficient_coverage") else pd.DataFrame(),
            "chart_type": "forecast",
            "data_classes": ["ESTIMATED_METRIC"],
        }

    if intent == "profitability_marketing":
        prof = get_profitability_overview(industry=industry, company=company)
        mkt = get_marketing_performance(industry=industry, company=company)
        return {
            "fn_name": "get_profitability_and_marketing",
            "industry": industry or "All Industries",
            "table": prof,
            "marketing_table": mkt,
            "chart_type": "bar",
            "x_col": "company",
            "y_col": "contribution_margin_pct",
            "data_classes": ["ESTIMATED_METRIC", "SYNTHETIC_DATA"],
        }

    if intent == "ab_experiment":
        exps = list_experiments()
        detail = analyze_experiment(int(exps.iloc[0]["id"])) if not exps.empty else {}
        return {
            "fn_name": "analyze_experiment",
            "industry": industry or "All Industries",
            "table": exps,
            "experiment_detail": detail,
            "chart_type": "table",
            "data_classes": ["SYNTHETIC_DATA"],
        }

    # executive_overview / strategic_recommendation
    kpi = compute_kpi_summary(industry=industry, company=company, state_name=state_name, city_name=city_name, period=period)
    cat_df = get_category_intelligence(industry=industry, company=company, state_name=state_name, period=period)
    return {
        "fn_name": "compute_kpi_summary+category_intelligence",
        "industry": industry or "All Industries",
        "kpi": kpi,
        "table": cat_df.head(8) if not cat_df.empty else pd.DataFrame(),
        "chart_type": "bar",
        "x_col": "demand_index",
        "y_col": "category",
        "data_classes": kpi.get("data_classes", ["SYNTHETIC_DATA"]),
    }
