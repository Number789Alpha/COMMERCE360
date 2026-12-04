"""
Navigation Sidebar covering:
- All 20 Platform Modules directly visible on screen
- Company Dashboards (15) organized inside per-industry select options
  (Food Delivery, Quick Commerce, E-Commerce, Mobility)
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


def _reset_company_selects(except_industry: str | None = None) -> None:
    for ind_name in config.INDUSTRY_COMPANIES:
        if ind_name != except_industry:
            key = f"sb_comp_sel_{ind_name}"
            if key in st.session_state:
                st.session_state[key] = f"Select {ind_name} company..."


def navigate_to_module(module_name: str) -> None:
    """Switch active page to a platform module."""
    st.session_state["c360_active_mode"] = "MODULE"
    st.session_state["c360_active_module"] = module_name
    _reset_company_selects()


def navigate_to_company(industry: str, company: str) -> None:
    """Switch active page to a dedicated company dashboard."""
    st.session_state["c360_active_mode"] = "COMPANY"
    st.session_state["c360_active_industry"] = industry
    st.session_state["c360_active_company"] = company
    _reset_company_selects(except_industry=industry)


def _on_company_select(industry: str) -> None:
    key = f"sb_comp_sel_{industry}"
    chosen = st.session_state.get(key)
    placeholder = f"Select {industry} company..."
    if chosen and chosen != placeholder:
        navigate_to_company(industry, chosen)


def render_sidebar() -> Tuple[str, str | None, str | None]:
    """Render sidebar with visible module buttons and per-industry company selectboxes."""
    if "c360_active_mode" not in st.session_state:
        st.session_state["c360_active_mode"] = "MODULE"
    if "c360_active_module" not in st.session_state:
        st.session_state["c360_active_module"] = "1. Executive Overview"

    active_mode = st.session_state["c360_active_mode"]
    active_mod = st.session_state["c360_active_module"]
    active_ind = st.session_state.get("c360_active_industry")
    active_comp = st.session_state.get("c360_active_company")

    with st.sidebar:
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:12px;'>"
            f"{logo_html(company=active_comp if active_mode == 'COMPANY' else None, size_px=36)}"
            f"<div><div style='font-family:Poppins,sans-serif;font-weight:700;font-size:18px;'>Commerce360</div>"
            f"<div style='font-size:11px;color:#94A3B8;'>Unified BI & AI Platform</div></div></div>",
            unsafe_allow_html=True,
        )

        for group_name, mods in MODULE_GROUPS.items():
            st.markdown(
                f"<div style='font-size:11px;font-weight:700;text-transform:uppercase;"
                f"letter-spacing:0.06em;color:#94A3B8;margin:10px 0 4px 2px;'>{group_name}</div>",
                unsafe_allow_html=True,
            )
            for mod in mods:
                is_active = active_mode == "MODULE" and active_mod == mod
                st.button(
                    mod,
                    key=f"nav_mod_{mod}",
                    type="primary" if is_active else "secondary",
                    on_click=navigate_to_module,
                    args=(mod,),
                    use_container_width=True,
                )

        st.markdown("---")
        st.markdown(
            "<div style='font-size:11px;font-weight:700;text-transform:uppercase;"
            "letter-spacing:0.06em;color:#94A3B8;margin:4px 0 6px 2px;'>Company Dashboards (15)</div>",
            unsafe_allow_html=True,
        )
        for ind_name, companies in config.INDUSTRY_COMPANIES.items():
            placeholder = f"Select {ind_name} company..."
            options = [placeholder] + companies
            sel_key = f"sb_comp_sel_{ind_name}"
            if sel_key not in st.session_state:
                if active_mode == "COMPANY" and active_ind == ind_name and active_comp in companies:
                    st.session_state[sel_key] = active_comp
                else:
                    st.session_state[sel_key] = placeholder

            st.selectbox(
                ind_name,
                options,
                key=sel_key,
                on_change=_on_company_select,
                args=(ind_name,),
            )

    if st.session_state["c360_active_mode"] == "COMPANY":
        return (
            "COMPANY_PAGE",
            st.session_state.get("c360_active_industry"),
            st.session_state.get("c360_active_company"),
        )
    return st.session_state["c360_active_module"], None, None
