"""
Standardized Company-Level Dashboard (Section 34):
Every one of the 15 companies gets its own themed page with:
- Header bar: logo, name, industry chip, data-class badge, Last/Next refresh IST
- Top filter row
- Row 1: 6 KPI cards with deltas and sparklines
- Row 2: Category Demand Index horizontal bar + subcategory drill-down
- Row 3: India Geography map beside state ranking table with low-sample flags
- Row 4: Trend & Forecast with 80/95% interval, model name & MAPE
- Row 5: Competitor Comparison Radar + peer table (peers in muted grey)
- Row 6: Business Panels Tabs (Marketing, Profitability Waterfall, Customers, A/B Tests, SWOT)
- Footer: Data Source Monitor + Trademark/Honesty notice
"""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

import config
from analytics.ab_testing import analyze_experiment, list_experiments
from analytics.category_analysis import get_category_intelligence, get_subcategory_drilldown
from analytics.competitive_analysis import generate_structured_swot, get_competitive_radar_scores
from analytics.customer_analysis import get_customer_rfm_and_clusters, get_new_vs_returning_summary
from analytics.geographic_analysis import get_state_intelligence
from analytics.kpi_engine import compute_kpi_summary, get_company_comparison_table, get_cohort_retention_matrix
from analytics.marketing_roi import get_marketing_performance
from analytics.profitability import get_waterfall_components
from forecasting.demand_forecasting import generate_demand_forecast
from frontend.components.charts import (
    chart_with_export,
    render_category_demand_bar,
    render_competitor_radar,
    render_forecast_chart,
)
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.filters import render_top_filters
from frontend.components.kpi_cards import render_6_kpi_row, render_about_page, render_header_bar
from frontend.components.maps import render_india_geo_map
from frontend.theme import apply_company_theme, style_plotly_fig


def render_company_dashboard(industry: str, company: str, allow_switcher: bool = True) -> None:
    """Render the full 6-row themed dashboard for any Commerce360 company."""
    if allow_switcher:
        sw1, sw2 = st.columns(2)
        ind_list = list(config.INDUSTRY_COMPANIES.keys())
        sel_ind = sw1.selectbox(
            "Select Industry",
            ind_list,
            index=ind_list.index(industry) if industry in ind_list else 0,
            key=f"cd_switch_ind_{industry}_{company}",
        )
        comp_list = config.INDUSTRY_COMPANIES[sel_ind]
        sel_comp = sw2.selectbox(
            f"Select Company ({sel_ind})",
            comp_list,
            index=comp_list.index(company) if (sel_ind == industry and company in comp_list) else 0,
            key=f"cd_switch_comp_{industry}_{company}",
        )
        industry, company = sel_ind, sel_comp

    apply_company_theme(st, company=company, industry=industry)
    cov = config.COMPANY_DATA_COVERAGE.get(company, {})
    primary_dc = cov.get("primary_data_class", "SYNTHETIC_DATA")

    render_header_bar(
        title=f"{company} Intelligence Dashboard",
        subtitle=cov.get("coverage_note", f"{industry} analytics view"),
        company=company,
        industry=industry,
        data_classes=[primary_dc, "ESTIMATED_METRIC"],
    )
    render_about_page(
        f"Dedicated company-level terminal for {company} within {industry}. Tracks KPIs, category demand, "
        f"state-wise footprint, demand forecasting, peer radar benchmarking, unit economics, customer cohorts, and SWOT.",
        business_questions=[
            f"How is {company} performing vs {industry} peers?",
            f"Which categories and states drive {company} demand?",
            f"What is {company}'s projected 30d demand and unit margin?",
        ],
    )

    f = render_top_filters(
        key_prefix=f"comp_{company}",
        fixed_industry=industry,
        fixed_company=company,
        show_peer_compare=True,
    )

    # Row 1: 6 KPI Cards
    with st.spinner("Computing KPIs..."):
        kpi = compute_kpi_summary(
            industry=industry,
            company=company,
            state_name=f["state_name"],
            city_name=f["city_name"],
            category=f["category"],
            period=f["period"] or "30d",
        )
    render_6_kpi_row(kpi, company=company)

    # Row 2: Category Demand Index + Subcategory Drilldown
    st.markdown("### Category Demand & Subcategory Drill-Down")
    cat_df = get_category_intelligence(
        industry=industry,
        company=company,
        state_name=f["state_name"],
        period=f["period"] or "30d",
    )
    c_left, c_right = st.columns([3, 2])
    with c_left:
        render_category_demand_bar(cat_df, company=company, period=f["period"] or "30d", key=f"cdi_{company}")
    with c_right:
        if not cat_df.empty:
            selected_cat = st.selectbox(
                "Drill down into Category Subcategories",
                cat_df["category"].tolist(),
                key=f"subcat_sel_{company}",
            )
            sub_df = get_subcategory_drilldown(industry, selected_cat, company=company, period=f["period"] or "30d")
            st.dataframe(sub_df, use_container_width=True, hide_index=True)

    # Row 3: Geography
    st.markdown("### Geographic Performance (28 States & 8 UTs)")
    state_df = get_state_intelligence(
        industry=industry,
        company=company,
        category=f["category"],
        period=f["period"] or "30d",
    )
    g1, g2 = st.columns([3, 2])
    with g1:
        render_india_geo_map(state_df, company=company, key=f"map_{company}")
    with g2:
        if not state_df.empty:
            st.dataframe(
                state_df[["state_name", "location_type", "total_orders", "revenue", "growth_pct", "coverage_status"]].head(15),
                use_container_width=True,
                hide_index=True,
            )

    # Row 4: Trend & Forecast
    st.markdown("### Demand Trend & Predictive Forecast")
    fc_col1, fc_col2 = st.columns([1, 3])
    with fc_col1:
        model_choice = st.selectbox(
            "Forecasting Model",
            ["Regression (Weather + Holidays)", "Exponential Smoothing", "ARIMA", "SARIMA", "Moving Average", "Prophet"],
            key=f"fc_model_{company}",
        )
        horizon = st.slider("Forecast Horizon (Days)", 7, 60, 30, key=f"fc_hor_{company}")
    with fc_col2:
        fc_res = generate_demand_forecast(
            industry=industry,
            company=company,
            state_name=f["state_name"],
            model_name=model_choice,
            horizon_days=horizon,
        )
        render_forecast_chart(fc_res, company=company, key=f"fc_plot_{company}")

    # Row 5: Competitor Comparison
    st.markdown(f"### Peer Comparison within {industry}")
    radar_df = get_competitive_radar_scores(industry)
    peer_df = get_company_comparison_table(industry=industry, period=f["period"] or "30d", state_name=f["state_name"])
    if f["peer"] and not peer_df.empty:
        peer_df = peer_df[peer_df["company"].isin([company, f["peer"]])]
    r1, r2 = st.columns([1, 1])
    with r1:
        render_competitor_radar(radar_df, focus_company=company, key=f"radar_{company}")
    with r2:
        st.dataframe(peer_df, use_container_width=True, hide_index=True)

    # Row 6: Business Panels Tabs
    st.markdown("### Deep-Dive Business Panels")
    tabs = st.tabs(["Marketing", "Profitability Waterfall", "Customers & Cohorts", "A/B Tests", "SWOT Analysis"])

    with tabs[0]:
        mkt_df = get_marketing_performance(industry=industry, company=company)
        st.dataframe(mkt_df, use_container_width=True, hide_index=True)
        st.caption("Attributed revenue and incremental revenue are reported separately.")

    with tabs[1]:
        wf = get_waterfall_components(company)
        if not wf.empty:
            fig_wf = go.Figure(
                go.Waterfall(
                    x=wf["step"],
                    y=wf["amount"],
                    measure=wf["measure"],
                )
            )
            style_plotly_fig(fig_wf, company=company, title=f"{company} Unit Contribution Waterfall ({wf['tag'].iloc[0]})")
            chart_with_export(
                fig_wf,
                wf,
                f"{company}_waterfall",
                f"ESTIMATED_METRIC ({wf['tag'].iloc[0]})",
                key=f"wf_{company}",
                explanation=f"Breaks down {company}'s net revenue into variable cost components down to unit contribution margin.",
            )
        if industry == "Food Delivery":
            st.info("Restaurant unit contribution = revenue - food cost - packaging - platform fees - promotions - other variable costs. Never confused with platform corporate profit.")

    with tabs[2]:
        cust_sum = get_new_vs_returning_summary(industry=industry, company=company)
        c1, c2, c3 = st.columns(3)
        c1.metric("Unique Customers (Anon)", f"{cust_sum['unique_customers']:,}")
        c2.metric("Repeat Customer Rate", f"{cust_sum['repeat_customer_rate_pct']}%")
        c3.metric("Returning Orders %", f"{cust_sum['returning_orders_pct']}%")
        cohort = get_cohort_retention_matrix(industry=industry, company=company)
        if not cohort.empty:
            st.dataframe(cohort, use_container_width=True)

    with tabs[3]:
        exps = list_experiments()
        comp_exps = exps[exps["company"] == company] if not exps.empty else exps
        if comp_exps.empty:
            st.info(f"No active company-specific experiment for {company}; showing cross-platform experiments in the A/B Testing Laboratory.")
        else:
            res = analyze_experiment(int(comp_exps.iloc[0]["id"]))
            st.json(res)

    with tabs[4]:
        swot = generate_structured_swot(industry, company)
        s1, s2 = st.columns(2)
        with s1:
            st.success("**Strengths**\n\n" + "\n".join(f"- {x}" for x in swot["strengths"]))
            st.info("**Opportunities**\n\n" + "\n".join(f"- {x}" for x in swot["opportunities"]))
        with s2:
            st.warning("**Weaknesses**\n\n" + "\n".join(f"- {x}" for x in swot["weaknesses"]))
            st.error("**Threats**\n\n" + "\n".join(f"- {x}" for x in swot["threats"]))
        st.markdown("**Verified Facts:** " + " | ".join(swot["facts"]))
        st.markdown(f"**Analyst Judgment:** {swot['analyst_judgment']}")
        st.markdown(f"**AI Text:** {swot['ai_summary']}")

    render_data_source_monitor_footer(
        sources_used=[f"{company} dataset / simulator slice", "Open-Meteo Weather", "Indian Holiday Calendar"],
        limitations=cov.get("coverage_note"),
    )
