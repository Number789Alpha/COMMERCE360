"""
Modules 17-20:
17. AI Commerce360 Analyst
18. Question Center
19. Business Recommendations
20. Reports & Data Reliability
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

import config
from ai.chatbot import ask_commerce360_analyst
from ai.recommendations import generate_business_recommendations
from automation.refresh_pipeline import run_refresh_pipeline
from automation.report_generator import build_executive_markdown_report, get_reliability_tables
from frontend.components.charts import chart_with_export, render_forecast_chart
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.kpi_cards import render_about_page, render_header_bar
from frontend.theme import apply_company_theme, data_class_badge_html, style_plotly_fig


def _render_ai_response_card(res: dict, key_prefix: str) -> None:
    st.markdown("### Answer")
    st.markdown(res["direct_answer"])

    if res.get("metrics"):
        cols = st.columns(len(res["metrics"]))
        for idx, (k, v) in enumerate(res["metrics"].items()):
            cols[idx].metric(k, str(v))

    if res.get("chart_type") == "forecast" and res.get("forecast_result"):
        render_forecast_chart(res["forecast_result"], key=f"{key_prefix}_fc")
    elif isinstance(res.get("table"), pd.DataFrame) and not res["table"].empty:
        tbl = res["table"]
        x_col = res.get("x_col")
        y_col = res.get("y_col")
        if x_col and y_col and x_col in tbl.columns and y_col in tbl.columns:
            fig = px.bar(tbl, x=x_col, y=y_col, text_auto=True)
            style_plotly_fig(fig, title=f"Verified Analytics Output ({res['whitelisted_fn']})")
            chart_with_export(
                fig,
                tbl,
                f"{key_prefix}_result",
                ", ".join(res["data_classes"]),
                key=f"{key_prefix}_bar",
                explanation=f"Visualizes the verified output returned by whitelisted read-only function `{res['whitelisted_fn']}` for {res['geography']} ({res['period']}).",
            )
        st.dataframe(tbl, use_container_width=True, hide_index=True)

    badges = " ".join(data_class_badge_html(dc) for dc in res.get("data_classes", []))
    st.markdown(
        f"**Period:** `{res['period']}` | **Geography:** `{res['geography']}` | "
        f"**Whitelisted Function:** `{res['whitelisted_fn']}` | **Data Labels:** {badges}",
        unsafe_allow_html=True,
    )
    st.info(f"**Business Interpretation:** {res['interpretation']}")
    st.caption(f"**Limitations:** {res['limitations']}")
    st.markdown(f"**Suggested Next Question:** *{res['next_question']}*")


def render_ai_analyst() -> None:
    """Module 17: AI Commerce360 Analyst (whitelisted read-only analytics only)."""
    apply_company_theme(st, company=None, industry="AI Analyst")
    render_header_bar(
        title="AI Commerce360 Analyst",
        subtitle="Natural-language questions routed to whitelisted read-only SQL/Python analytics (zero free-form SQL)",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )
    render_about_page(
        "Translates natural-language questions into intent + extracted entities, runs strictly whitelisted read-only analytics functions "
        "(never free-form LLM SQL), and returns a verified 8-part answer with chart, data labels, limitations, and next question.",
        business_questions=[
            "Which food delivery platform performs better in a city/state?",
            "Which e-commerce platform has the higher return rate?",
            "What will demand look like next month?",
        ],
    )

    sample_qs = [
        "Which food delivery platform performs better in Karnataka?",
        "Which e-commerce platform has the higher return rate?",
        "Which categories have the highest demand in Quick Commerce?",
        "Which state is the strongest growth opportunity?",
        "What will demand look like next month for Zomato?",
        "Show A/B test winner and contribution impact",
    ]
    chosen_sample = st.selectbox("Sample Business Questions", ["(Type your own below)"] + sample_qs, key="ai_sample")
    default_q = "" if chosen_sample == "(Type your own below)" else chosen_sample
    question = st.text_input("Ask Commerce360 Analyst", value=default_q or sample_qs[0], key="ai_q_input")

    if st.button("Run Grounded Analysis", type="primary", key="ai_run_btn"):
        with st.spinner("Classifying intent and executing whitelisted read-only analytics..."):
            res = ask_commerce360_analyst(question)
        _render_ai_response_card(res, key_prefix="ai_analyst")

    render_data_source_monitor_footer(sources_used=["Read-Only Analytics Engine", "Whitelisted Function Router"])


def render_question_center() -> None:
    """Module 18: Guided Question Center generating real analyses (not static FAQs)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Question Center (Guided Analysis Builder)",
        subtitle="Select industry, company, geography, category, period & objective to run a verified analysis",
        data_classes=["HISTORICAL_DATASET", "SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )
    render_about_page(
        "Builds structured analytical queries using guided selectors (industry, company, geography, period, objective) "
        "and executes live analytics against the database rather than static FAQ text.",
        business_questions=[
            "Compare peers, analyze demand, predict next month, or generate strategy for any slice",
        ],
    )

    c1, c2, c3 = st.columns(3)
    ind = c1.selectbox("Industry", list(config.INDUSTRY_COMPANIES.keys()), key="qc_ind")
    comp = c2.selectbox("Company", ["All Peers"] + config.INDUSTRY_COMPANIES[ind], key="qc_comp")
    obj = c3.selectbox("Objective", ["compare", "analyze", "predict", "recommend"], key="qc_obj")

    c4, c5 = st.columns(2)
    geo = c4.selectbox("State / Geography", ["All India", "Karnataka", "Maharashtra", "Delhi", "Tamil Nadu", "Telangana", "Gujarat"], key="qc_geo")
    per = c5.selectbox("Period", ["7d", "30d", "3m", "6m"], index=1, key="qc_per")

    geo_phrase = "" if geo == "All India" else f"in {geo}"
    comp_phrase = "" if comp == "All Peers" else f"for {comp}"
    if obj == "compare":
        q = f"Compare platforms in {ind} {geo_phrase} over {per}"
    elif obj == "predict":
        q = f"Forecast demand next month in {ind} {comp_phrase} {geo_phrase}"
    elif obj == "recommend":
        q = f"Recommend profitability and marketing strategy for {ind} {comp_phrase}"
    else:
        q = f"Analyze top categories in {ind} {comp_phrase} {geo_phrase} over {per}"

    st.code(f"Generated Query: {q}")
    if st.button("Generate Real Analysis", type="primary", key="qc_run"):
        res = ask_commerce360_analyst(q)
        _render_ai_response_card(res, key_prefix="qc")

    render_data_source_monitor_footer(sources_used=["Guided Question Engine"])


def render_business_recommendations() -> None:
    """Module 19: Fact-backed Business Recommendations."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Business Recommendations Engine",
        subtitle="Prioritized decisions with explicit quantitative reasoning and data-class labels",
        data_classes=["ESTIMATED_METRIC", "HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Synthesizes Category Demand Index leaders, state-level growth opportunities, return/cancellation leakage, and unit economics "
        "into prioritized P1/P2 strategic recommendations with transparent reasoning.",
        business_questions=[
            "Which platform, category, or region should a business prioritize and why?",
        ],
    )

    ind = st.selectbox("Filter by Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="rec_ind")
    recs = generate_business_recommendations(industry=None if ind == "All" else ind)
    for rec in recs:
        badge = data_class_badge_html(str(rec["data_class"]))
        st.markdown(
            f"""
            <div class='c360-card' style='margin-bottom:12px;'>
                <div style='display:flex;justify-content:space-between;align-items:center;'>
                    <span style='color:#4F8CFF;font-weight:700;font-size:12px;'>{rec['priority']} | {rec['industry']}</span>
                    {badge}
                </div>
                <div style='font-family:Poppins,sans-serif;font-size:17px;font-weight:600;margin:6px 0;'>{rec['title']}</div>
                <div style='color:#E8ECF5;margin-bottom:6px;'><strong>Reasoning:</strong> {rec['reasoning']}</div>
                <div style='color:#22C55E;font-size:13px;'><strong>Expected Impact:</strong> {rec['expected_impact']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    render_data_source_monitor_footer(sources_used=["Category Demand Index", "State Growth", "Profitability Engine"])


def render_reports_and_reliability() -> None:
    """Module 20: Reports, Data Quality Audit, 30-Min Refresh Trigger & Export."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Reports & Data Reliability Center",
        subtitle="30-minute refresh monitor, ingestion audit logs, data quality checks & executive export",
        data_classes=["PUBLIC_DATA", "HISTORICAL_DATASET", "SYNTHETIC_DATA"],
    )
    render_about_page(
        "Audits pipeline reliability, 30-minute scheduled refresh runs, per-source ingestion counts, automated data quality assertions "
        "(null rate, duplicates, positive ranges), and generates downloadable executive Markdown reports.",
        business_questions=[
            "When did each data source last refresh and did quality checks pass?",
            "How do I export a summary reliability report?",
        ],
    )

    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Trigger 30-Min Refresh Cycle Now", type="primary"):
            with st.spinner("Running simulator, replay, Open-Meteo weather, holidays & KPI snapshots..."):
                out = run_refresh_pipeline(trigger_type="manual_ui")
            st.success(f"Refresh `{out['run_id']}` finished: {out['status']} ({out['sources_succeeded']} ok, {out['sources_failed']} failed)")
            st.cache_data.clear()
    with c2:
        md_rep = build_executive_markdown_report(period="30d")
        st.download_button(
            "Download Executive Reliability Report (.md)",
            data=md_rep.encode("utf-8"),
            file_name="commerce360_executive_report.md",
            mime="text/markdown",
        )

    rel = get_reliability_tables()
    if not rel["ingestion_logs"].empty:
        fig_ing = px.bar(
            rel["ingestion_logs"].head(12),
            x="job_name",
            y="records_inserted",
            color="status",
            text_auto=True,
        )
        style_plotly_fig(fig_ing, title="Recent Ingestion Job Volume by Pipeline Step")
        chart_with_export(
            fig_ing,
            rel["ingestion_logs"],
            "ingestion_audit_logs",
            "SYSTEM_AUDIT",
            "rep_ing_bar",
            explanation="Displays records inserted per recent ingestion job (simulator, replay, weather, holidays, ETL) and highlights any failures.",
        )

    t1, t2, t3, t4 = st.tabs(["Refresh History", "Data Sources", "Ingestion Logs", "Data Quality Checks"])
    with t1:
        st.dataframe(rel["refreshes"], use_container_width=True, hide_index=True)
    with t2:
        st.dataframe(rel["sources"], use_container_width=True, hide_index=True)
    with t3:
        st.dataframe(rel["ingestion_logs"], use_container_width=True, hide_index=True)
    with t4:
        st.dataframe(rel["data_quality"], use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(sources_used=["refresh_history", "ingestion_logs", "data_quality_results"])
