"""
Modules 9-12:
9. Historical Analytics
10. Predictive Intelligence
11. Competitive Intelligence
12. Pricing & Discount
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

import config
from analytics.competitive_analysis import generate_structured_swot, get_competitive_radar_scores
from analytics.kpi_engine import (
    get_cohort_retention_matrix,
    get_company_comparison_table,
    get_historical_trends,
    load_unified_transactions,
)
from forecasting.demand_forecasting import generate_demand_forecast
from forecasting.model_comparison import SUPPORTED_MODELS, compare_forecast_models
from frontend.components.charts import chart_with_export, render_competitor_radar, render_forecast_chart
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.kpi_cards import render_about_page, render_header_bar
from frontend.theme import apply_company_theme, style_plotly_fig


def render_historical_analytics() -> None:
    """Module 9: Historical Trends, MoM/YoY Growth, Seasonality, Cohort Retention."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Historical Analytics & Cohort Retention",
        subtitle="Immutable historical snapshots across 7d, 30d, 3m, 6m, 1y, 3y & custom windows",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Explores longitudinal performance across daily, weekly, monthly, quarterly, and yearly aggregations, "
        "including day-of-week seasonality, period growth rates, and monthly customer retention cohorts.",
        business_questions=[
            "How have revenue and orders evolved over 3m/6m/1y?",
            "Which days of the week generate peak demand?",
            "How well do customer cohorts retain in month 1, 2, 3+?",
        ],
    )

    c1, c2, c3, c4 = st.columns(4)
    ind = c1.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="hist_ind")
    comp_opts = ["All"] + (config.INDUSTRY_COMPANIES[ind] if ind != "All" else [])
    comp = c2.selectbox("Company", comp_opts, key="hist_comp")
    per = c3.selectbox("Period", ["7d", "30d", "3m", "6m", "1y", "3y"], index=3, key="hist_per")
    gran = c4.selectbox("Granularity", ["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"], index=1, key="hist_gran")

    tr = get_historical_trends(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
        granularity=gran,
        period=per,
    )
    if not tr.empty:
        fig = px.line(tr, x="dt", y=["net_revenue", "rolling_7_orders"], markers=True)
        style_plotly_fig(fig, title=f"{gran} Revenue & Rolling Trend ({per})")
        chart_with_export(
            fig,
            tr,
            f"historical_{gran}_{per}",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "hist_line",
            explanation=f"Tracks {gran.lower()} net revenue alongside the rolling order average over the {per} window to separate structural growth from short-term spikes.",
        )

        g1, g2 = st.columns(2)
        with g1:
            fig_g = px.bar(tr, x="dt", y="period_growth_pct")
            style_plotly_fig(fig_g, title=f"{gran} Period-over-Period Growth (%)")
            chart_with_export(
                fig_g,
                tr,
                f"growth_{gran}_{per}",
                "HISTORICAL_DATASET / SYNTHETIC_DATA",
                "hist_growth",
                explanation="Bars above zero show net revenue expansion compared to the immediately preceding period; negative bars indicate contraction.",
            )
        with g2:
            raw_tx = load_unified_transactions(
                industry=None if ind == "All" else ind,
                company=None if comp == "All" else comp,
            )
            if not raw_tx.empty:
                raw_tx["day_of_week"] = pd.to_datetime(raw_tx["txn_date"]).dt.day_name()
                day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                dow_df = raw_tx.groupby("day_of_week", as_index=False).agg(orders=("txn_ref", "count"), revenue=("net_amount", "sum"))
                dow_df["day_of_week"] = pd.Categorical(dow_df["day_of_week"], categories=day_order, ordered=True)
                dow_df = dow_df.sort_values("day_of_week")
                fig_dow = px.bar(dow_df, x="day_of_week", y="orders", color="orders", text_auto=True)
                style_plotly_fig(fig_dow, title="Day-of-Week Seasonality (Orders)")
                chart_with_export(
                    fig_dow,
                    dow_df,
                    "dow_seasonality",
                    "HISTORICAL_DATASET / SYNTHETIC_DATA",
                    "hist_dow",
                    explanation="Captures weekly demand seasonality from Monday to Sunday, highlighting Friday–Sunday weekend surges.",
                )

    st.markdown("#### Monthly Customer Cohort Retention (%)")
    cohort = get_cohort_retention_matrix(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
    )
    if not cohort.empty:
        fig_c = px.imshow(cohort, text_auto=True, aspect="auto", color_continuous_scale="Blues")
        style_plotly_fig(fig_c, title="Cohort Retention Heatmap (% Active by Month Offset)")
        chart_with_export(
            fig_c,
            cohort.reset_index(),
            "cohort_retention",
            "HISTORICAL_DATASET / SYNTHETIC_DATA",
            "hist_cohort",
            explanation="Each row is an acquisition month cohort and each column (0, 1, 2...) shows the percentage of customers returning in subsequent months.",
        )

    render_data_source_monitor_footer(sources_used=["Unified Historical Snapshots"])


def render_predictive_intelligence() -> None:
    """Module 10: Forecasting with 6 Models, Weather & Holidays, Chronological Backtesting."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Predictive Intelligence & Backtesting",
        subtitle="6 forecasting models with Open-Meteo weather, Indian holidays & chronological validation",
        data_classes=["ESTIMATED_METRIC", "PUBLIC_DATA", "HISTORICAL_DATASET"],
    )
    render_about_page(
        "Forecasts future daily orders or revenue using 6 statistical and regression models enriched with live Open-Meteo weather "
        "and Indian holiday indicators. Models are evaluated chronologically before issuing projections.",
        business_questions=[
            "What will demand look like next month?",
            "Which forecasting model achieves the lowest backtest RMSE & MAPE?",
        ],
    )

    c1, c2, c3, c4 = st.columns(4)
    ind = c1.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="pred_ind")
    comp_opts = ["All"] + (config.INDUSTRY_COMPANIES[ind] if ind != "All" else [])
    comp = c2.selectbox("Company", comp_opts, key="pred_comp")
    model = c3.selectbox("Model", SUPPORTED_MODELS, index=5, key="pred_model")
    horizon = c4.slider("Horizon (Days)", 7, 60, 30, key="pred_hor")

    fc = generate_demand_forecast(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
        model_name=model,
        horizon_days=horizon,
    )
    render_forecast_chart(fc, company=None if comp == "All" else comp, key="pred_main_chart")

    st.markdown("#### Chronological Model Backtesting Comparison (MAE, RMSE, MAPE, sMAPE)")
    with st.spinner("Running chronological backtest across all 6 models..."):
        bt_df = compare_forecast_models(
            industry=None if ind == "All" else ind,
            company=None if comp == "All" else comp,
        )
    if not bt_df.empty:
        fig_bt = px.bar(bt_df, x="model_name", y="rmse", color="rmse", text_auto=".2f")
        style_plotly_fig(fig_bt, title="Backtest Error Comparison by Model (Lower RMSE is Better)")
        chart_with_export(
            fig_bt,
            bt_df,
            "forecast_backtest_comparison",
            "ESTIMATED_METRIC",
            "pred_bt_bar",
            explanation="Compares out-of-sample chronological holdout RMSE across all 6 models on identical training/test splits so you can select the most accurate forecaster.",
        )
        st.dataframe(bt_df, use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(
        sources_used=["Historical Demand Series", "Open-Meteo Weather (PUBLIC_DATA)", "Indian Holidays (PUBLIC_DATA)"],
        limitations="Forecasts are generated only when >=28 days of history are present.",
    )


def render_competitive_intelligence() -> None:
    """Module 11: Within-Industry Competitive Radar & Separated SWOT."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Competitive Intelligence & SWOT",
        subtitle="10-dimension peer benchmarking inside each industry; Facts, Judgment & AI separated",
        data_classes=["ESTIMATED_METRIC", "HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Benchmarks each company strictly against peers in its own industry across 10 operational and financial dimensions, "
        "and generates a SWOT profile keeping verified facts, analyst judgment, and AI text explicitly separated.",
        business_questions=[
            "Where does a platform outperform or lag its direct peers?",
            "What are the verified facts vs analyst takeaways in its SWOT?",
        ],
    )

    c1, c2 = st.columns(2)
    ind = c1.selectbox("Industry", list(config.INDUSTRY_COMPANIES.keys()), key="ci_ind")
    comp = c2.selectbox("Focus Company", config.INDUSTRY_COMPANIES[ind], key="ci_comp")

    radar_df = get_competitive_radar_scores(ind)
    peer_df = get_company_comparison_table(ind, period="30d")

    r1, r2 = st.columns([1, 1])
    with r1:
        render_competitor_radar(radar_df, focus_company=comp, key="ci_radar")
    with r2:
        st.markdown("#### Peer Performance Matrix")
        st.dataframe(peer_df, use_container_width=True, hide_index=True)

    swot = generate_structured_swot(ind, comp)
    st.markdown(f"#### Structured SWOT — {comp} ({ind})")
    s1, s2 = st.columns(2)
    with s1:
        st.success("**Strengths**\n\n" + "\n".join(f"- {x}" for x in swot["strengths"]))
        st.info("**Opportunities**\n\n" + "\n".join(f"- {x}" for x in swot["opportunities"]))
    with s2:
        st.warning("**Weaknesses**\n\n" + "\n".join(f"- {x}" for x in swot["weaknesses"]))
        st.error("**Threats**\n\n" + "\n".join(f"- {x}" for x in swot["threats"]))

    st.markdown("**1. Verified Facts:** " + " | ".join(swot["facts"]))
    st.markdown(f"**2. Analyst Judgment:** {swot['analyst_judgment']}")
    st.markdown(f"**3. AI Narrative:** {swot['ai_summary']}")
    render_data_source_monitor_footer(sources_used=["Company Performance Matrix", "30d Peer Transactions"])


def render_pricing_and_discount() -> None:
    """Module 12: Pricing, AOV & Discount Elasticity Analysis."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Pricing & Discount Intelligence",
        subtitle="Discount depth vs AOV, net realization, and cancellation/return behavior",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Examines how promotional discount tiers (0–5%, 5–12%, 12–20%, 20%+) affect order volume, average net realization, "
        "and order cancellation rates across platforms within an industry.",
        business_questions=[
            "Do deeper discounts actually increase net order value?",
            "Which discount band drives volume without spiking cancellations?",
        ],
    )

    ind = st.selectbox("Industry", list(config.INDUSTRY_COMPANIES.keys()), key="pr_ind")
    df = load_unified_transactions(industry=ind)
    if not df.empty:
        df["discount_pct"] = ((df["discount_amount"] / df["gross_amount"].clip(lower=1.0)) * 100.0).round(1)
        df["discount_band"] = pd.cut(
            df["discount_pct"],
            bins=[-1, 5, 12, 20, 100],
            labels=["0-5%", "5-12%", "12-20%", "20%+"],
        )
        band_grp = (
            df.groupby(["company", "discount_band"], as_index=False, observed=True)
            .agg(orders=("txn_ref", "count"), avg_net=("net_amount", "mean"), cancel_pct=("is_cancelled", lambda s: float(s.astype(bool).mean() * 100)))
        )
        p1, p2 = st.columns(2)
        with p1:
            fig = px.bar(band_grp, x="discount_band", y="orders", color="company", barmode="group")
            style_plotly_fig(fig, title=f"{ind}: Order Volume by Discount Band")
            chart_with_export(
                fig,
                band_grp,
                f"pricing_bands_{ind}",
                "HISTORICAL_DATASET / SYNTHETIC_DATA",
                "pr_band",
                explanation="Shows how transaction volume is distributed across promo discount tiers for each company.",
            )
        with p2:
            fig_net = px.line(band_grp, x="discount_band", y="avg_net", color="company", markers=True)
            style_plotly_fig(fig_net, title=f"{ind}: Avg Net Realization (INR) by Discount Band")
            chart_with_export(
                fig_net,
                band_grp,
                f"pricing_net_{ind}",
                "HISTORICAL_DATASET / SYNTHETIC_DATA",
                "pr_net_line",
                explanation="Reveals whether higher discount tiers erode average net ticket size or attract larger baskets.",
            )
        st.dataframe(band_grp.round(2), use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(sources_used=["Order & Ride Pricing Records"])
