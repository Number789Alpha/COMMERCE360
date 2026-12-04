"""
Modules 6-8:
6. Live Tracking Center (demonstration, clearly labelled)
7. State & City Intelligence (28 states + 8 UTs + Platform Dominance colors + coverage-gap view)
8. Category Intelligence (configurable Category Demand Index + India dominance map + taxonomy mapping)
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

import config
from analytics.category_analysis import get_category_intelligence, get_subcategory_drilldown
from analytics.geographic_analysis import get_city_drilldown, get_dominant_platform_by_state, get_state_intelligence
from backend.database import get_engine, session_scope
from backend.models.orm import Company, Industry, OrderStatusEvent, RideStatusEvent
from database.taxonomy.taxonomy import TAXONOMY
from frontend.components.charts import chart_with_export, render_category_demand_bar
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.kpi_cards import render_about_page, render_header_bar
from frontend.components.maps import render_india_geo_map, render_india_platform_dominance_map
from frontend.theme import apply_company_theme, style_plotly_fig
from ingestion.synthetic.simulator import run_simulation_cycle


def render_live_tracking_center() -> None:
    """Module 6: Live Tracking Center (demonstration, clearly labelled)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Live Tracking Center (Demonstration Feed)",
        subtitle="Real-time style order & ride lifecycle status stream via simulator & FastAPI webhooks",
        data_classes=["SYNTHETIC_DATA", "REAL_API"],
    )
    render_about_page(
        "Simulates and displays real-time order and ride lifecycle transitions across all 4 industries. "
        "Authorized merchant webhooks connect to the exact same FastAPI ingestion schema.",
        business_questions=[
            "What stage are live orders/rides currently in?",
            "How do lifecycle events flow through the FastAPI webhook layer?",
        ],
    )

    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown("#### Simulate Live Webhook Event")
        ind = st.selectbox("Industry", list(config.INDUSTRY_COMPANIES.keys()), key="ltc_ind")
        comp = st.selectbox("Company", config.INDUSTRY_COMPANIES[ind], key="ltc_comp")
        status = st.selectbox("Lifecycle Status", config.STATUS_FLOWS[ind], key="ltc_status")
        ref_id = st.text_input("Order / Ride Ref", value=f"DEMO-{uuid.uuid4().hex[:6].upper()}", key="ltc_ref")
        if st.button("Emit Lifecycle Event", type="primary"):
            with session_scope(readonly=False) as s:
                comp_obj = s.query(Company).filter_by(name=comp).first()
                ind_obj = s.query(Industry).filter_by(name=ind).first()
                if ind == "Mobility":
                    s.add(RideStatusEvent(ride_ref=ref_id, company_id=comp_obj.id, status=status, event_timestamp=datetime.now(), notes="Manual UI simulator trigger", data_class="SYNTHETIC_DATA"))
                else:
                    s.add(OrderStatusEvent(order_ref=ref_id, industry_id=ind_obj.id, company_id=comp_obj.id, status=status, event_timestamp=datetime.now(), notes="Manual UI simulator trigger", data_class="SYNTHETIC_DATA"))
            st.success(f"Recorded `{status}` event for {ref_id} ({comp}) [SYNTHETIC_DATA].")

        if st.button("Run Full Simulator Batch"):
            with session_scope(readonly=False) as s:
                res = run_simulation_cycle(s, orders_per_cycle=10, rides_per_cycle=5)
            st.success(f"Simulated {res['orders']} orders, {res['rides']} rides, {res['events']} status events.")

    with c2:
        st.markdown("#### Recent Lifecycle Events Stream")
        with get_engine(readonly=True).connect() as conn:
            ord_ev = pd.read_sql(
                text(
                    "SELECT ose.order_ref AS ref, i.name AS industry, c.name AS company, "
                    "ose.status, ose.event_timestamp, ose.data_class "
                    "FROM order_status_events ose "
                    "JOIN industries i ON ose.industry_id = i.id "
                    "JOIN companies c ON ose.company_id = c.id "
                    "ORDER BY ose.id DESC LIMIT 25"
                ),
                conn,
            )
            ride_ev = pd.read_sql(
                text(
                    "SELECT rse.ride_ref AS ref, 'Mobility' AS industry, c.name AS company, "
                    "rse.status, rse.event_timestamp, rse.data_class "
                    "FROM ride_status_events rse "
                    "JOIN companies c ON rse.company_id = c.id "
                    "ORDER BY rse.id DESC LIMIT 15"
                ),
                conn,
            )
        combined = pd.concat([ord_ev, ride_ev], ignore_index=True).sort_values("event_timestamp", ascending=False)
        st.dataframe(combined, use_container_width=True, hide_index=True)

        if not combined.empty:
            st_cnt = combined.groupby(["status", "industry"], as_index=False).agg(events=("ref", "count"))
            fig_ev = px.bar(st_cnt, x="status", y="events", color="industry", barmode="stack")
            style_plotly_fig(fig_ev, title="Live Event Distribution by Lifecycle Stage")
            chart_with_export(
                fig_ev,
                st_cnt,
                "live_event_stages",
                "SYNTHETIC_DATA",
                "ltc_stage_bar",
                explanation="Summarizes recent simulated and webhook-ingested events across each industry's operational lifecycle stages.",
            )

    render_data_source_monitor_footer(sources_used=["Commerce360 Simulator", "FastAPI Webhook Schema"])


def render_geographic_intelligence() -> None:
    """Module 7: State & City Intelligence (28 States, 8 UTs, platform dominance colors & coverage-gap flags)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="State & City Geographic Intelligence",
        subtitle="28 States & 8 Union Territories with platform-dominance shading, city drill-down & coverage guardrails",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Maps commerce performance across all 28 Indian States and 8 Union Territories. Toggle between Leading Platform brand colors "
        "and Revenue Heatmaps, enforce minimum sample thresholds to avoid noisy rankings, and drill into city tiers.",
        business_questions=[
            "Which state is the strongest growth opportunity?",
            "Which platform leads each state by usage %?",
            "Which regions have low sample coverage?",
        ],
    )

    f1, f2, f3, f4, f5 = st.columns(5)
    ind = f1.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="geo_ind")
    cat_opts = ["All"] + (list(TAXONOMY[ind].keys()) if ind != "All" else [])
    cat = f2.selectbox("Category", cat_opts, key="geo_cat")
    comp_opts = ["All"] + (config.INDUSTRY_COMPANIES[ind] if ind != "All" else [])
    comp = f3.selectbox("Company", comp_opts, key="geo_comp")
    per = f4.selectbox("Period", ["7d", "30d", "3m", "6m", "1y"], index=1, key="geo_per")
    min_n = f5.number_input("Min Sample Size", min_value=5, max_value=200, value=config.MIN_REGION_SAMPLE_SIZE, step=5)

    map_mode = st.radio(
        "India Map Display Mode",
        ["Leading Platform Brand Colors (% Usage)", "Revenue & Coverage Heatmap"],
        horizontal=True,
        key="geo_map_mode",
    )

    state_df = get_state_intelligence(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
        category=None if cat == "All" else cat,
        period=per,
        min_sample_size=int(min_n),
    )

    m1, m2 = st.columns([3, 2])
    with m1:
        if map_mode == "Leading Platform Brand Colors (% Usage)":
            dom_df = get_dominant_platform_by_state(
                industry=None if ind == "All" else ind,
                category=None if cat == "All" else cat,
                period=per,
                min_sample_size=int(min_n),
            )
            render_india_platform_dominance_map(
                dom_df,
                title=f"India Platform Dominance Map ({ind} / {cat})",
                key="geo_dom_map",
            )
        else:
            render_india_geo_map(state_df, company=None if comp == "All" else comp, key="geo_main_map")
    with m2:
        st.markdown("#### State Rankings (Sufficient Coverage)")
        sufficient = state_df[~state_df["is_low_coverage"]]
        st.dataframe(sufficient[["state_name", "region", "total_orders", "revenue", "growth_pct", "data_class"]], use_container_width=True, hide_index=True)

    # Regional Breakdown Bar Chart
    if not sufficient.empty:
        reg_grp = sufficient.groupby("region", as_index=False).agg(orders=("total_orders", "sum"), revenue=("revenue", "sum"))
        fig_reg = px.bar(reg_grp.sort_values("revenue", ascending=False), x="region", y="revenue", color="region", text_auto=".2s")
        style_plotly_fig(fig_reg, title="Revenue by Indian Macro-Region (INR)")
        chart_with_export(
            fig_reg,
            reg_grp,
            "india_regional_revenue",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "geo_reg_bar",
            explanation="Aggregates covered states into North, South, West, East, Central, and Northeast macro-regions to highlight regional concentration.",
        )

    st.markdown("#### Coverage-Gap & Low-Sample Regions")
    gaps = state_df[state_df["is_low_coverage"]]
    st.warning(f"{len(gaps)} of {len(state_df)} States/UTs fall below minimum sample threshold ({int(min_n)} txns) and are flagged.")
    st.dataframe(gaps[["state_name", "location_type", "region", "total_orders", "coverage_status"]], use_container_width=True, hide_index=True)

    st.markdown("#### City Drill-Down")
    sel_state = st.selectbox("Filter City Drill-Down by State", ["All"] + state_df["state_name"].tolist(), key="geo_city_st")
    city_df = get_city_drilldown(
        state_name=None if sel_state == "All" else sel_state,
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
        period=per,
    )
    st.dataframe(city_df, use_container_width=True, hide_index=True)
    render_data_source_monitor_footer(sources_used=["Location Master (28 States + 8 UTs)", "Unified Transactions"])


def render_category_intelligence() -> None:
    """Module 8: Category Intelligence (Industry -> Category -> Subcategory + Configurable CDI + India Map)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Category Intelligence & Demand Index",
        subtitle="Standardized Industry -> Category -> Subcategory taxonomy with configurable CDI weights",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )
    render_about_page(
        "Evaluates consumer demand across standardized categories using the 0–100 Category Demand Index (CDI), "
        "drills into subcategories, shows which platform dominates each state for the selected category, and exposes raw-to-standard mappings.",
        business_questions=[
            "Which categories have the highest demand in a state?",
            "Which platform leads each state for a specific category?",
            "How do source labels map into the Commerce360 taxonomy?",
        ],
    )

    c1, c2, c3 = st.columns(3)
    ind = c1.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="cat_ind")
    per = c2.selectbox("Period", ["7d", "30d", "3m", "6m"], index=1, key="cat_per")
    state = c3.selectbox("State", ["All"] + sorted({s["state_name"] for s in get_state_intelligence()["state_name"].to_frame().to_dict("records")}), key="cat_st")

    with st.expander("Configure Category Demand Index (CDI) Weights (Default: 35 / 25 / 20 / 10 / 10)"):
        w1, w2, w3, w4, w5 = st.columns(5)
        weights = {
            "order_share": w1.slider("Order Share %", 0.0, 1.0, config.CDI_WEIGHTS["order_share"], 0.05),
            "growth_rate": w2.slider("Growth Rate %", 0.0, 1.0, config.CDI_WEIGHTS["growth_rate"], 0.05),
            "repeat_rate": w3.slider("Repeat Rate %", 0.0, 1.0, config.CDI_WEIGHTS["repeat_rate"], 0.05),
            "rating": w4.slider("Rating", 0.0, 1.0, config.CDI_WEIGHTS["rating"], 0.05),
            "margin": w5.slider("Margin %", 0.0, 1.0, config.CDI_WEIGHTS["margin"], 0.05),
        }

    cat_df = get_category_intelligence(
        industry=None if ind == "All" else ind,
        state_name=None if state == "All" else state,
        period=per,
        weights=weights,
    )
    render_category_demand_bar(cat_df, period=per, key="cat_mod_bar")
    st.dataframe(cat_df, use_container_width=True, hide_index=True)

    if not cat_df.empty:
        st.markdown("#### Category State-Level Platform Dominance & Subcategory Drill-Down")
        sel_ind = cat_df.iloc[0]["industry"] if ind == "All" else ind
        avail_cats = cat_df[cat_df["industry"] == sel_ind]["category"].tolist()
        if avail_cats:
            sel_cat = st.selectbox("Select Category for State Map & Subcategory Drill-Down", avail_cats, key="cat_sub_sel")
            d1, d2 = st.columns([3, 2])
            with d1:
                dom_cat_df = get_dominant_platform_by_state(industry=sel_ind, category=sel_cat, period=per)
                render_india_platform_dominance_map(
                    dom_cat_df,
                    title=f"{sel_ind} › {sel_cat}: Leading Platform Color & Usage % Across India",
                    key="cat_dom_map",
                )
            with d2:
                sub_df = get_subcategory_drilldown(sel_ind, sel_cat, period=per)
                if not sub_df.empty:
                    fig_sub = px.bar(sub_df, x="subcategory", y="orders", color="subcategory", text_auto=True)
                    style_plotly_fig(fig_sub, title=f"Subcategory Breakdown — {sel_cat}")
                    chart_with_export(
                        fig_sub,
                        sub_df,
                        f"subcategory_{sel_cat}",
                        "HISTORICAL_DATASET / SYNTHETIC_DATA",
                        "cat_sub_bar",
                        explanation=f"Drills down inside {sel_cat} to show order volume across its constituent subcategories.",
                    )
                st.dataframe(sub_df, use_container_width=True, hide_index=True)

    with st.expander("Source Label -> Standard Taxonomy Mapping Table"):
        with get_engine(readonly=True).connect() as conn:
            map_df = pd.read_sql(
                text(
                    "SELECT i.name AS industry, cm.source_system, cm.source_label, cat.name AS standard_category "
                    "FROM category_mapping cm "
                    "JOIN industries i ON cm.industry_id = i.id "
                    "JOIN categories cat ON cm.category_id = cat.id "
                    "ORDER BY i.name, cm.source_system"
                ),
                conn,
            )
        st.dataframe(map_df, use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(sources_used=["Standard Category Taxonomy", "category_mapping"])
