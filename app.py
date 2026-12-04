"""
Commerce360 — Unified Commerce Intelligence Platform (Single Streamlit App for all 20 Modules & 15 Companies).
Run: streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

import config
from database.seed_data import seed_all
from frontend.components.company_dashboard import render_company_dashboard
from frontend.components.sidebar import render_sidebar
from frontend.pages.ai_questions_recs_reports import (
    render_ai_analyst,
    render_business_recommendations,
    render_question_center,
    render_reports_and_reliability,
)
from frontend.pages.executive_and_industries import render_executive_overview, render_industry_module
from frontend.pages.history_forecast_competitive import (
    render_competitive_intelligence,
    render_historical_analytics,
    render_predictive_intelligence,
    render_pricing_and_discount,
)
from frontend.pages.ab_testing_page import render_ab_testing_lab
from frontend.pages.marketing_profit_customer_ab import (
    render_customer_intelligence,
    render_marketing_analytics,
    render_profitability,
)
from frontend.pages.tracking_geo_category import (
    render_category_intelligence,
    render_geographic_intelligence,
    render_live_tracking_center,
)

icon_path = config.LOGOS_DIR / "favicon.png"
st.set_page_config(
    page_title="Commerce360",
    page_icon=str(icon_path) if icon_path.exists() else "📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def _ensure_database_ready() -> bool:
    """Initialize schema and seed baseline data once if the database is empty."""
    seed_all()
    return True


_ensure_database_ready()

selected_module, sel_industry, sel_company = render_sidebar()

if selected_module == "COMPANY_PAGE" and sel_industry and sel_company:
    render_company_dashboard(sel_industry, sel_company)
elif selected_module.startswith("1."):
    render_executive_overview()
elif selected_module.startswith("2."):
    render_industry_module("Food Delivery")
elif selected_module.startswith("3."):
    render_industry_module("Quick Commerce")
elif selected_module.startswith("4."):
    render_industry_module("E-Commerce")
elif selected_module.startswith("5."):
    render_industry_module("Mobility")
elif selected_module.startswith("6."):
    render_live_tracking_center()
elif selected_module.startswith("7."):
    render_geographic_intelligence()
elif selected_module.startswith("8."):
    render_category_intelligence()
elif selected_module.startswith("9."):
    render_historical_analytics()
elif selected_module.startswith("10."):
    render_predictive_intelligence()
elif selected_module.startswith("11."):
    render_competitive_intelligence()
elif selected_module.startswith("12."):
    render_pricing_and_discount()
elif selected_module.startswith("13."):
    render_marketing_analytics()
elif selected_module.startswith("14."):
    render_profitability()
elif selected_module.startswith("15."):
    render_customer_intelligence()
elif selected_module.startswith("16."):
    render_ab_testing_lab()
elif selected_module.startswith("17."):
    render_ai_analyst()
elif selected_module.startswith("18."):
    render_question_center()
elif selected_module.startswith("19."):
    render_business_recommendations()
elif selected_module.startswith("20."):
    render_reports_and_reliability()
