"""
Modules 1-5:
1. Executive Overview (Clean high-level summary + directory to dedicated pages)
2. Food Delivery
3. Quick Commerce
4. E-Commerce
5. Mobility
"""
from __future__ import annotations

import plotly.express as px
import streamlit as st

import config
from analytics.category_analysis import get_category_intelligence
from analytics.geographic_analysis import get_dominant_platform_by_state, get_state_intelligence
from analytics.kpi_engine import (
    compute_kpi_summary,
    get_company_comparison_table,
    load_unified_transactions,
)
from frontend.components.charts import chart_with_export, render_category_demand_bar
from frontend.components.company_dashboard import render_company_dashboard
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.filters import render_top_filters
from frontend.components.kpi_cards import render_6_kpi_row, render_about_page, render_header_bar
from frontend.components.maps import render_india_platform_dominance_map
from frontend.components.sidebar import MODULE_DESCRIPTIONS, MODULE_GROUPS, navigate_to_module
from frontend.theme import apply_company_theme, style_plotly_fig


def render_executive_overview() -> None:
    """Module 1: Focused Executive Overview linking cleanly to dedicated pages for every section."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Commerce360 — Executive Overview",
        subtitle="High-level pulse across 4 industries. Open dedicated pages below or from the sidebar.",
        company=None,
        industry="All 4 Industries",
        data_classes=["HISTORICAL_DATASET", "PUBLIC_DATA", "SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )
    render_about_page(
        "Executive command center summarizing cross-industry scale, growth, and data health across Food Delivery, "
        "Quick Commerce, E-Commerce, and Mobility. Deep-dive charts live on their own dedicated pages to keep each view focused.",
        business_questions=[
            "How is total multi-industry volume & revenue trending?",
            "Which vertical drives the highest net revenue?",
            "Which dedicated module answers my specific question?",
        ],
    )

    f1, f2 = st.columns(2)
    ind_filter = f1.selectbox("Scope by Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="exec_ind_sel")
    period = f2.selectbox("Reporting Window", ["7d", "30d", "3m", "6m", "1y"], index=1, key="exec_per_sel")

    st.markdown("### 1. Platform Pulse (Key Metrics)")
    kpi = compute_kpi_summary(
        industry=None if ind_filter == "All" else ind_filter,
        period=period,
    )
    render_6_kpi_row(kpi, company=None)

    # Top Movers Highlight Strip
    top_cats = get_category_intelligence(industry=None if ind_filter == "All" else ind_filter, period=period)
    st_df = get_state_intelligence(industry=None if ind_filter == "All" else ind_filter, period=period)
    covered_st = st_df[~st_df["is_low_coverage"]] if not st_df.empty else st_df
    h1, h2, h3 = st.columns(3)
    if not top_cats.empty:
        tc = top_cats.iloc[0]
        h1.info(f"**Top Category (CDI):** {tc['category']} ({tc['industry']}) — CDI {tc['demand_index']}/100")
    if not covered_st.empty:
        ts = covered_st.sort_values("growth_pct", ascending=False).iloc[0]
        h2.success(f"**Fastest Growing State:** {ts['state_name']} ({ts['growth_pct']:+.1f}% MoM)")
    h3.warning(f"**Coverage Guardrail:** {int(st_df['is_low_coverage'].sum()) if not st_df.empty else 0} regions flagged < {config.MIN_REGION_SAMPLE_SIZE} txns")

    st.markdown("### 2. Industry Performance Snapshot")
    df = load_unified_transactions(industry=None if ind_filter == "All" else ind_filter)
    c_chart, c_cards = st.columns([3, 2])
    with c_chart:
        if not df.empty:
            ind_grp = (
                df.groupby("industry", as_index=False)
                .agg(orders=("txn_ref", "count"), revenue=("net_amount", "sum"), aov=("net_amount", "mean"))
                .sort_values("revenue", ascending=False)
            )
            fig = px.bar(ind_grp, x="industry", y="revenue", color="industry", text_auto=".2s")
            style_plotly_fig(fig, title="Net Revenue by Industry (INR)")
            chart_with_export(
                fig,
                ind_grp,
                "exec_industry_revenue",
                "HISTORICAL_DATASET & SYNTHETIC_DATA",
                "exec_ind_rev",
                explanation="Compares total net revenue (INR) generated across the four tracked commerce verticals. Use the industry buttons on the right to inspect company-level splits.",
            )
    with c_cards:
        ind_module_map = [
            ("2. Food Delivery", "Food Delivery", "Zomato, Swiggy, magicpin, EatSure, Domino's & Pizza Hut"),
            ("3. Quick Commerce", "Quick Commerce", "Blinkit, Zepto & Swiggy Instamart (10–30 min delivery)"),
            ("4. E-Commerce", "E-Commerce", "Amazon India, Flipkart & Meesho (GMV & return rates)"),
            ("5. Mobility", "Mobility", "Uber, Ola & Rapido (bike, auto, cab & peak demand)"),
        ]
        for mod_key, ind_name, desc in ind_module_map:
            st.markdown(
                f"<div class='c360-card' style='padding:12px;margin-bottom:8px;'>"
                f"<div style='font-weight:700;font-size:14px;color:#E8ECF5;'>{ind_name}</div>"
                f"<div style='font-size:12px;color:#8B95AD;margin:4px 0;'>{desc}</div></div>",
                unsafe_allow_html=True,
            )
            st.button(
                f"Open {ind_name} Page →",
                key=f"exec_jump_{ind_name}",
                on_click=navigate_to_module,
                args=(mod_key,),
                use_container_width=True,
            )

    st.markdown("### 3. Specialized Intelligence Pages")
    st.caption(
        "All specialized analytical modules (including Geography, Category Intelligence, Forecasting, and the A/B Testing Laboratory) "
        "are displayed below on separate dedicated pages. Click any button to open that page."
    )
    dir_groups = [
        ("Operations, Geography & Trends", MODULE_GROUPS["Operations, Geography & Trends"]),
        ("Forecasting & Competition", MODULE_GROUPS["Forecasting & Competition"]),
        ("Growth, Profit & Experiments", MODULE_GROUPS["Growth, Profit & Experiments"]),
        ("AI & Governance", MODULE_GROUPS["AI & Governance"]),
    ]
    for grp_title, mods in dir_groups:
        st.markdown(f"#### {grp_title}")
        cols = st.columns(len(mods))
        for col, mod_name in zip(cols, mods):
            with col:
                st.markdown(
                    f"<div class='c360-card' style='padding:14px;min-height:135px;'>"
                    f"<div style='font-weight:700;font-size:14px;color:#4F8CFF;margin-bottom:6px;'>{mod_name}</div>"
                    f"<div style='font-size:12.5px;color:#E8ECF5;line-height:1.45;'>"
                    f"{MODULE_DESCRIPTIONS.get(mod_name, '')}</div></div>",
                    unsafe_allow_html=True,
                )
                st.button(
                    "Open Page →",
                    key=f"dir_btn_{mod_name}",
                    on_click=navigate_to_module,
                    args=(mod_name,),
                    use_container_width=True,
                )

    render_data_source_monitor_footer(
        sources_used=["Swiggy/Zomato/BigBasket/Amazon/Uber historical datasets", "Simulator", "Open-Meteo", "Indian Holidays"],
        limitations="Executive Overview summarizes cross-industry totals; open individual pages for deep dives.",
    )


def render_industry_module(industry: str) -> None:
    """Modules 2-5: Dedicated Industry Intelligence with company selectbox & platform-colored India dominance map."""
    apply_company_theme(st, company=None, industry=industry)
    companies = config.INDUSTRY_COMPANIES[industry]

    view_choice = st.selectbox(
        f"Select {industry} View / Company Dashboard",
        [f"{industry} — Industry Overview (All Companies)"] + companies,
        key=f"ind_view_{industry}",
    )

    if view_choice != f"{industry} — Industry Overview (All Companies)":
        render_company_dashboard(industry, view_choice, allow_switcher=False)
        return

    render_header_bar(
        title=f"{industry} Intelligence",
        subtitle=f"Within-industry peer comparison across {', '.join(companies)}",
        company=None,
        industry=industry,
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )

    industry_about = {
        "Food Delivery": "Compares India's leading food delivery platforms and QSR chains on order share, AOV, delivery speed, meal-hour peaks, and state-level dominance.",
        "Quick Commerce": "Analyzes 10–30 minute dark-store players on basket size, delivery SLA, category growth, stockout risk, and state-level market leadership.",
        "E-Commerce": "Evaluates horizontal marketplaces on GMV, order share, category mix, discount sensitivity, and return-rate leakage.",
        "Mobility": "Tracks ride-hailing platforms across bikes, autos, economy cabs, premium cabs, shared, outstation, and rentals with peak-hour demand.",
    }
    render_about_page(
        industry_about.get(industry, f"Within-industry analytics for {industry}."),
        business_questions=[
            f"Which {industry.lower()} platform leads in each state?",
            f"Which categories drive demand in {industry}?",
            "How do peers compare on AOV, ratings, and cancellations?",
        ],
    )

    f = render_top_filters(f"ind_{industry}", fixed_industry=industry)
    kpi = compute_kpi_summary(
        industry=industry,
        company=f["company"],
        state_name=f["state_name"],
        city_name=f["city_name"],
        category=f["category"],
        period=f["period"] or "30d",
    )
    render_6_kpi_row(kpi, company=f["company"])

    # Peer Comparison Bar + Table
    comp_df = get_company_comparison_table(industry=industry, period=f["period"] or "30d", state_name=f["state_name"])
    c1, c2 = st.columns([3, 2])
    with c1:
        if not comp_df.empty:
            y_metric = "return_pct" if industry == "E-Commerce" else "revenue"
            title = "Return Rate % by Platform" if industry == "E-Commerce" else f"{industry} Revenue by Platform (INR)"
            explain = (
                "Highlights return-rate % across E-Commerce platforms; higher bars indicate greater reverse-logistics margin leakage."
                if industry == "E-Commerce"
                else f"Compares net revenue (INR) strictly within {industry} peers for the selected geography and period."
            )
            fig = px.bar(comp_df, x="company", y=y_metric, color="company", text_auto=True)
            style_plotly_fig(fig, title=title, industry=industry)
            chart_with_export(
                fig,
                comp_df,
                f"{industry}_peer_comp",
                "HISTORICAL_DATASET / SYNTHETIC_DATA",
                f"ind_bar_{industry}",
                explanation=explain,
            )
    with c2:
        st.markdown("#### Within-Industry Peer Table")
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

    # NEW: Platform-Colored India Dominance Map per Industry & Category
    cat_label = f["category"] or "All Categories"
    st.markdown(f"#### India Platform Dominance Map — {industry} ({cat_label})")
    dom_df = get_dominant_platform_by_state(
        industry=industry,
        category=f["category"],
        period=f["period"] or "30d",
    )
    m_left, m_right = st.columns([3, 2])
    with m_left:
        render_india_platform_dominance_map(
            dom_df,
            title=f"{industry}: Leading Platform Color & Usage % by State ({cat_label})",
            key=f"ind_dom_map_{industry}",
        )
    with m_right:
        st.markdown("#### State Leadership & Usage %")
        show_cols = ["state_name", "dominant_company", "dominant_share_pct", "total_orders", "coverage_status"]
        st.dataframe(dom_df[show_cols].head(18), use_container_width=True, hide_index=True)

    # Industry-specific analytical modules
    tx_df = load_unified_transactions(industry=industry, company=f["company"], state_name=f["state_name"], category=f["category"])
    if industry == "Food Delivery" and not tx_df.empty:
        st.markdown("#### Peak Meal-Hour Order Distribution")
        tx_df["hour"] = tx_df["txn_timestamp"].dt.hour
        hr_grp = tx_df.groupby(["hour", "company"], as_index=False).agg(orders=("txn_ref", "count"))
        fig_fd = px.line(hr_grp, x="hour", y="orders", color="company", markers=True)
        style_plotly_fig(fig_fd, title="Food Delivery Hourly Demand Curve (Lunch & Dinner Peaks)")
        chart_with_export(
            fig_fd,
            hr_grp,
            "food_delivery_hourly",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "fd_hr_curve",
            explanation="Shows order volume by hour of day across Food Delivery platforms, highlighting lunch (12–14h) and dinner (19–22h) demand peaks.",
        )

    elif industry == "Quick Commerce":
        st.markdown("#### Quick-Commerce Stockout Risk & Delivery SLA")
        q1, q2 = st.columns(2)
        with q1:
            cat_df_qc = get_category_intelligence(industry="Quick Commerce", period=f["period"] or "30d")
            if not cat_df_qc.empty:
                cat_df_qc["stockout_risk"] = cat_df_qc["growth_rate_pct"].apply(lambda g: "HIGH RISK" if g > 10 else "NORMAL")
                st.dataframe(cat_df_qc[["category", "total_orders", "growth_rate_pct", "demand_index", "stockout_risk", "data_class"]], use_container_width=True, hide_index=True)
        with q2:
            if not tx_df.empty:
                fig_sla = px.histogram(tx_df, x="eta_minutes", color="company", nbins=15, barmode="overlay")
                style_plotly_fig(fig_sla, title="Delivery Time Distribution (Minutes)")
                chart_with_export(
                    fig_sla,
                    tx_df[["company", "eta_minutes"]].head(300),
                    "qc_delivery_sla",
                    "SYNTHETIC_DATA",
                    "qc_sla_hist",
                    explanation="Displays delivery duration spread (minutes) across Quick Commerce players to benchmark 10–20 minute dark-store fulfillment speed.",
                )

    elif industry == "E-Commerce" and not tx_df.empty:
        st.markdown("#### E-Commerce Return Rate by Category")
        ret_cat = (
            tx_df.groupby(["category", "company"], as_index=False)
            .agg(return_rate_pct=("is_returned", lambda s: round(float(s.astype(bool).mean() * 100.0), 2)), orders=("txn_ref", "count"))
        )
        fig_ret = px.bar(ret_cat, x="category", y="return_rate_pct", color="company", barmode="group")
        style_plotly_fig(fig_ret, title="Return Rate % by Category & Platform")
        chart_with_export(
            fig_ret,
            ret_cat,
            "ecommerce_category_returns",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "ecom_cat_ret",
            explanation="Reveals which E-Commerce categories (e.g., Fashion, Footwear) generate the highest return rates per marketplace.",
        )

    elif industry == "Mobility" and not tx_df.empty:
        st.markdown("#### Ride Category Preference & Peak Hour Demand")
        hr_grp = tx_df.assign(hour=tx_df["txn_timestamp"].dt.hour).groupby(["hour", "category"], as_index=False).agg(rides=("txn_ref", "count"))
        fig_h = px.line(hr_grp, x="hour", y="rides", color="category", markers=True)
        style_plotly_fig(fig_h, title="Hourly Ride Demand by Mobility Category")
        chart_with_export(
            fig_h,
            hr_grp,
            "mobility_hourly_demand",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "mob_hr",
            explanation="Tracks hourly trip volume across Bike, Auto, Economy Cab, Premium Cab, Shared, Outstation, and Rentals to pinpoint morning and evening commute peaks.",
        )

    cat_df = get_category_intelligence(industry=industry, company=f["company"], state_name=f["state_name"], period=f["period"] or "30d")
    render_category_demand_bar(cat_df, company=f["company"], period=f["period"] or "30d", key=f"ind_cdi_{industry}")

    render_data_source_monitor_footer(
        sources_used=[f"{industry} public/historical proxies + synthetic simulator"],
        limitations="Companies are only compared within their own industry.",
    )
