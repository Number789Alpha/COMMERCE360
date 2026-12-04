"""
Navigation Sidebar covering all 20 Modules (grouped into logical sections) + 15 Company Dashboards.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import streamlit as st

import config
from frontend.theme import logo_html

MODULES: List[str] = [
    "1. Executive Overview",
    "2. Food Delivery",
    "3. Quick Commerce",
    "4. E-Commerce",
    "5. Mobility",
    "6. Live Tracking Center",
    "7. State & City Intelligence",
    "8. Category Intelligence",
    "9. Historical Analytics",
    "10. Predictive Intelligence",
    "11. Competitive Intelligence",
    "12. Pricing & Discount",
    "13. Marketing Analytics",
    "14. Profitability",
    "15. Customer Intelligence",
    "16. A/B Testing Laboratory",
    "17. AI Commerce360 Analyst",
    "18. Question Center",
    "19. Business Recommendations",
    "20. Reports & Data Reliability",
]

MODULE_GROUPS: Dict[str, List[str]] = {
    "Overview & Industries": [
        "1. Executive Overview",
        "2. Food Delivery",
        "3. Quick Commerce",
        "4. E-Commerce",
        "5. Mobility",
    ],
    "Operations, Geography & Trends": [
        "6. Live Tracking Center",
        "7. State & City Intelligence",
        "8. Category Intelligence",
        "9. Historical Analytics",
    ],
    "Forecasting & Competition": [
        "10. Predictive Intelligence",
        "11. Competitive Intelligence",
        "12. Pricing & Discount",
    ],
    "Growth, Profit & Experiments": [
        "13. Marketing Analytics",
        "14. Profitability",
        "15. Customer Intelligence",
        "16. A/B Testing Laboratory",
    ],
    "AI & Governance": [
        "17. AI Commerce360 Analyst",
        "18. Question Center",
        "19. Business Recommendations",
        "20. Reports & Data Reliability",
    ],
}

MODULE_DESCRIPTIONS: Dict[str, str] = {
    "1. Executive Overview": "High-level pulse across all 4 industries with KPI summaries and direct links to each specialized page.",
    "2. Food Delivery": "Compare Zomato, Swiggy, magicpin, EatSure, Domino's India & Pizza Hut India within Food Delivery.",
    "3. Quick Commerce": "Analyze Blinkit, Zepto & Swiggy Instamart order share, delivery speed, and category stockout risk.",
    "4. E-Commerce": "Track Amazon India, Flipkart & Meesho GMV, AOV, category mix, and return-rate differences.",
    "5. Mobility": "Compare Uber, Ola & Rapido ride categories, surge trends, cancellations, and peak-hour demand.",
    "6. Live Tracking Center": "Demonstration order & ride lifecycle feed powered by the simulator and FastAPI webhooks.",
    "7. State & City Intelligence": "India performance across 28 States & 8 UTs with city drill-downs and low-sample coverage flags.",
    "8. Category Intelligence": "Standardized Industry → Category → Subcategory hierarchy and configurable Category Demand Index (0–100).",
    "9. Historical Analytics": "Daily, weekly, monthly, quarterly & yearly revenue trends, period growth, and cohort retention.",
    "10. Predictive Intelligence": "6 forecasting models (including weather & Indian holidays), confidence bands, and backtest accuracy.",
    "11. Competitive Intelligence": "10-dimension peer radar charts and structured SWOT separating facts, analyst judgment & AI text.",
    "12. Pricing & Discount": "Discount depth bands vs basket AOV, net realization, and cancellation impact.",
    "13. Marketing Analytics": "Ad spend, CAC, CTR, conversion, ROAS, and attributed vs incremental revenue kept separate.",
    "14. Profitability": "Gross/net margin, cost per order, and unit contribution waterfalls tagged actual, estimated, or assumed.",
    "15. Customer Intelligence": "Anonymised new vs returning splits, RFM segmentation, K-Means clusters, churn risk & CLV.",
    "16. A/B Testing Laboratory": "Sample size planner, z-test & Welch t-test selecting winners by contribution per customer.",
    "17. AI Commerce360 Analyst": "Ask natural-language business questions answered strictly via whitelisted read-only analytics.",
    "18. Question Center": "Guided selectors (industry, company, geography, period, objective) running live verified analyses.",
    "19. Business Recommendations": "Prioritized, fact-backed strategic actions with quantitative reasoning and expected impact.",
    "20. Reports & Data Reliability": "30-minute refresh monitor, ingestion audit logs, data quality checks & Markdown report export.",
}


def navigate_to_module(module_name: str) -> None:
    """Callback helper to switch the active page from buttons on Executive Overview."""
    st.session_state["c360_nav_mode"] = "Platform Modules (20)"
    for grp, mods in MODULE_GROUPS.items():
        if module_name in mods:
            st.session_state["sb_group"] = grp
            break
    st.session_state["sb_module"] = module_name


def navigate_to_company(industry: str, company: str) -> None:
    """Callback helper to jump directly to a Company Dashboard."""
    st.session_state["c360_nav_mode"] = "Company Dashboards (15)"
    st.session_state["sb_ind"] = industry
    st.session_state["sb_comp"] = company


def render_sidebar() -> Tuple[str, str | None, str | None]:
    """Render sidebar navigation and return (selected_module, selected_industry, selected_company)."""
    with st.sidebar:
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:10px;'>"
            f"{logo_html(None, 36)}"
            f"<div><div style='font-family:Poppins,sans-serif;font-weight:700;font-size:18px;'>Commerce360</div>"
            f"<div style='font-size:11px;color:#8B95AD;'>Unified BI & AI Platform</div></div></div>",
            unsafe_allow_html=True,
        )

        if "c360_nav_mode" not in st.session_state:
            st.session_state["c360_nav_mode"] = "Platform Modules (20)"

        nav_mode = st.radio(
            "Navigation Mode",
            ["Platform Modules (20)", "Company Dashboards (15)"],
            horizontal=True,
            key="c360_nav_mode",
        )

        if nav_mode == "Company Dashboards (15)":
            ind = st.selectbox("Industry", list(config.INDUSTRY_COMPANIES.keys()), key="sb_ind")
            comp = st.selectbox("Company", config.INDUSTRY_COMPANIES[ind], key="sb_comp")
            return "COMPANY_PAGE", ind, comp

        if "sb_group" not in st.session_state:
            st.session_state["sb_group"] = "Overview & Industries"
        group = st.selectbox("Section", list(MODULE_GROUPS.keys()), key="sb_group")
        group_mods = MODULE_GROUPS[group]
        if st.session_state.get("sb_module") not in group_mods:
            st.session_state["sb_module"] = group_mods[0]

        module = st.radio("Pages in Section", group_mods, key="sb_module")
        st.caption(MODULE_DESCRIPTIONS.get(module, ""))
        return module, None, None
