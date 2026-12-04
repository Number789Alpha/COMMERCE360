"""
Modules 13-16:
13. Marketing Analytics
14. Profitability
15. Customer Intelligence
16. A/B Testing Laboratory
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from analytics.ab_testing import analyze_experiment, calculate_required_sample_size, list_experiments
from analytics.customer_analysis import get_customer_rfm_and_clusters, get_new_vs_returning_summary
from analytics.marketing_roi import get_marketing_performance
from analytics.profitability import get_profitability_overview, get_waterfall_components
from frontend.components.charts import chart_with_export
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.kpi_cards import render_about_page, render_header_bar
from frontend.theme import apply_company_theme, style_plotly_fig


def render_marketing_analytics() -> None:
    """Module 13: Marketing Analytics (Attributed vs Incremental revenue kept separate)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Marketing & Acquisition Intelligence",
        subtitle="Spend, CAC, CTR, conversion, ROAS & incremental vs attributed revenue separation",
        data_classes=["SYNTHETIC_DATA", "ESTIMATED_METRIC"],
    )
    render_about_page(
        "Evaluates paid acquisition efficiency across channels using CAC, CTR, conversion rate, ROAS, and campaign profitability. "
        "Attributed revenue and modeled incremental revenue are kept strictly separate.",
        business_questions=[
            "Which campaigns deliver true incremental ROAS vs inflated attributed revenue?",
            "What is the customer acquisition cost (CAC) by channel?",
        ],
    )

    ind = st.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="mkt_ind")
    df = get_marketing_performance(industry=None if ind == "All" else ind)
    if not df.empty:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Ad Spend", f"Rs {df['spend'].sum():,.0f}")
        k2.metric("Attributed Revenue", f"Rs {df['attributed_revenue'].sum():,.0f}")
        k3.metric("Incremental Revenue", f"Rs {df['incremental_revenue'].sum():,.0f}")
        k4.metric("Avg CAC", f"Rs {df['cac'].mean():,.0f}")

        m1, m2 = st.columns(2)
        with m1:
            fig = px.bar(
                df.head(12),
                x="company",
                y=["attributed_revenue", "incremental_revenue"],
                barmode="group",
                color_discrete_sequence=["#4F8CFF", "#22C55E"],
            )
            style_plotly_fig(fig, title="Attributed vs Incremental Revenue by Company (INR)")
            chart_with_export(
                fig,
                df,
                "marketing_roi",
                "SYNTHETIC_DATA",
                "mkt_rev",
                explanation="Compares platform-claimed attributed revenue (blue) against modeled incremental lift (green) to guard against over-crediting organic repeat orders.",
            )
        with m2:
            fig_ch = px.scatter(
                df,
                x="cac",
                y="roas_incremental",
                size="spend",
                color="channel",
                hover_data=["company", "campaign_name"],
            )
            style_plotly_fig(fig_ch, title="Channel Efficiency: Incremental ROAS vs CAC (INR)")
            chart_with_export(
                fig_ch,
                df,
                "marketing_channel_efficiency",
                "SYNTHETIC_DATA",
                "mkt_eff_scat",
                explanation="Plots Customer Acquisition Cost (x-axis) against Incremental ROAS (y-axis). Top-left bubbles represent the most capital-efficient acquisition channels.",
            )
        st.dataframe(df, use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(
        sources_used=["Campaign Metrics"],
        limitations="Attributed revenue includes organic/repeat overlap; incremental revenue isolates modeled lift.",
    )


def render_profitability() -> None:
    """Module 14: Unit Economics & Profitability Waterfall."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Profitability & Unit Economics",
        subtitle="Gross/net revenue, contribution margin, cost per order & restaurant unit waterfall",
        data_classes=["ESTIMATED_METRIC", "HISTORICAL_DATASET"],
    )
    render_about_page(
        "Breaks down gross-to-net revenue, variable fulfillment costs, cost per order, and contribution margins. "
        "Every cost input is explicitly tagged actual, estimated, or assumed, and restaurant unit economics are kept separate from platform profit.",
        business_questions=[
            "Which platforms maintain healthy positive contribution margins?",
            "How much revenue is absorbed by food/COGS, platform fees, promos, and logistics?",
        ],
    )

    ind = st.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="prof_ind")
    df = get_profitability_overview(industry=None if ind == "All" else ind)
    if not df.empty:
        p1, p2 = st.columns([1, 1])
        with p1:
            fig_m = px.bar(
                df.sort_values("contribution_margin_pct", ascending=True),
                x="contribution_margin_pct",
                y="company",
                color="industry",
                orientation="h",
                text_auto=".1f",
            )
            style_plotly_fig(fig_m, title="Contribution Margin % by Company")
            chart_with_export(
                fig_m,
                df,
                "profitability_margins",
                "ESTIMATED_METRIC",
                "prof_margin_bar",
                explanation="Compares estimated unit contribution margin % across platforms. Longer bars indicate stronger post-variable-cost unit economics.",
            )
        with p2:
            comp = st.selectbox("Select Company for Contribution Waterfall", df["company"].tolist(), key="prof_comp")
            wf = get_waterfall_components(comp)
            if not wf.empty:
                fig = go.Figure(go.Waterfall(x=wf["step"], y=wf["amount"], measure=wf["measure"]))
                style_plotly_fig(fig, company=comp, title=f"{comp} Contribution Waterfall (tag: {wf['tag'].iloc[0]})")
                chart_with_export(
                    fig,
                    wf,
                    f"waterfall_{comp}",
                    f"ESTIMATED_METRIC ({wf['tag'].iloc[0]})",
                    "prof_wf",
                    explanation=f"Traces {comp}'s net revenue step-by-step through food/COGS, packaging, platform fees, promos, and logistics to final unit contribution.",
                )

        st.dataframe(
            df[["industry", "company", "gross_revenue", "net_revenue", "gross_margin_pct", "contribution_margin_pct", "cost_per_order", "marketing_roi", "tag_status", "data_class"]],
            use_container_width=True,
            hide_index=True,
        )

    st.info(
        "Formula (Food Delivery): Restaurant contribution = revenue - food cost - packaging - "
        "platform fees - promotions - other variable costs. Restaurant unit economics are never "
        "conflated with platform corporate profitability."
    )
    render_data_source_monitor_footer(sources_used=["Cost Records", "Profitability Snapshots"])


def render_customer_intelligence() -> None:
    """Module 15: RFM, K-Means Clustering, CLV & Churn Risk (Anonymised IDs only)."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="Customer Intelligence (Anonymised)",
        subtitle="New vs returning, RFM segmentation, K-Means clustering, churn risk & CLV estimates",
        data_classes=["ESTIMATED_METRIC", "HISTORICAL_DATASET"],
    )
    render_about_page(
        "Segments anonymised customer IDs (`CUST_XXXXX`) using Recency-Frequency-Monetary (RFM) rules and live K-Means clustering "
        "to quantify repeat behavior, Customer Lifetime Value (CLV), churn risk, and category affinities.",
        business_questions=[
            "What share of orders comes from repeat vs new customers?",
            "Which RFM segments carry high CLV or elevated churn risk?",
        ],
    )

    c1, c2 = st.columns(2)
    ind = c1.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key="cust_ind")
    comp_opts = ["All"] + (config.INDUSTRY_COMPANIES[ind] if ind != "All" else [])
    comp = c2.selectbox("Company", comp_opts, key="cust_comp")

    summary = get_new_vs_returning_summary(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Unique Anon IDs", f"{summary['unique_customers']:,}")
    m2.metric("Repeat Customer Rate", f"{summary['repeat_customer_rate_pct']}%")
    m3.metric("New Orders %", f"{summary['new_orders_pct']}%")
    m4.metric("Returning Orders %", f"{summary['returning_orders_pct']}%")

    rfm_df = get_customer_rfm_and_clusters(
        industry=None if ind == "All" else ind,
        company=None if comp == "All" else comp,
    )
    if not rfm_df.empty:
        r1, r2 = st.columns(2)
        with r1:
            fig = px.scatter(
                rfm_df.head(500),
                x="recency_days",
                y="monetary_value",
                color="rfm_segment",
                size="frequency",
                hover_data=["customer_anon_id", "predicted_clv", "churn_risk", "kmeans_cluster"],
            )
            style_plotly_fig(fig, title="RFM & K-Means Customer Segments (Anonymised IDs)")
            chart_with_export(
                fig,
                rfm_df.head(500),
                "customer_rfm",
                "ESTIMATED_METRIC",
                "cust_rfm",
                explanation="Plots customer recency (days since last order) vs monetary spend, sized by order frequency. Top-left Champions represent the highest-value retained cohort.",
            )
        with r2:
            cat_pref: pd.DataFrame = summary["category_preferences"]
            if not cat_pref.empty:
                fig_cp = px.bar(cat_pref.head(10), x="category", y="unique_customers", color="avg_spend", text_auto=True)
                style_plotly_fig(fig_cp, title="Top Categories by Unique Active Customers")
                chart_with_export(
                    fig_cp,
                    cat_pref,
                    "customer_category_affinity",
                    "HISTORICAL_DATASET / SYNTHETIC_DATA",
                    "cust_cat_pref",
                    explanation="Shows which categories attract the broadest unique customer base and highest average spend per customer.",
                )

        seg_sum = (
            rfm_df.groupby("rfm_segment", as_index=False)
            .agg(customers=("customer_anon_id", "count"), avg_clv=("predicted_clv", "mean"), avg_churn_risk=("churn_risk", "mean"))
        )
        st.dataframe(seg_sum.round(2), use_container_width=True, hide_index=True)

    render_data_source_monitor_footer(sources_used=["Anonymised Customer Metrics"])


def render_ab_testing_lab() -> None:
    """Module 16: A/B Testing Laboratory."""
    apply_company_theme(st, company=None)
    render_header_bar(
        title="A/B Testing Laboratory",
        subtitle="Sample size planning, two-proportion z-test, Welch t-test & primary-metric winner selection",
        data_classes=["SYNTHETIC_DATA"],
    )
    render_about_page(
        "Designs and evaluates controlled pricing, delivery-threshold, checkout, and driver-incentive experiments. "
        "Winners are chosen strictly by a primary economic metric (contribution per customer), never raw order count.",
        business_questions=[
            "How large a sample is needed before calling an A/B test?",
            "Does a 20% discount beat 10% on net contribution per customer?",
        ],
    )

    with st.expander("Sample Size & Duration Calculator", expanded=False):
        s1, s2, s3, s4 = st.columns(4)
        base_r = s1.number_input("Baseline Conversion Rate", 0.01, 0.90, 0.14, 0.01)
        mde = s2.number_input("Relative MDE (e.g. 0.15 = +15%)", 0.02, 0.50, 0.15, 0.01)
        daily_traf = s3.number_input("Daily Visitors (Total)", 100, 100000, 2000, 100)
        req_n = calculate_required_sample_size(base_r, mde)
        days_needed = max(1, int((req_n * 2) / daily_traf))
        s4.metric("Required Sample / Variant", f"{req_n:,}", f"~{days_needed} days")

    exps = list_experiments()
    if exps.empty:
        st.info("No experiments configured.")
        return

    sel_name = st.selectbox("Select Experiment", exps["name"].tolist(), key="ab_exp_sel")
    eid = int(exps[exps["name"] == sel_name].iloc[0]["id"])
    res = analyze_experiment(eid)

    if "error" in res:
        st.error(res["error"])
        return

    st.markdown(f"**Hypothesis:** {res['hypothesis']}")
    st.markdown(f"**Primary Decision Metric:** `{res['primary_metric']}` (Winner is decided by contribution per customer, NOT raw order count)")

    conv = res["conversion_test"]
    prim = res["primary_metric_test"]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Control Conv / Mean Contrib", f"{conv['p_a']*100:.1f}% | Rs {prim['mean_a']:.2f}")
    k2.metric("Variant Conv / Mean Contrib", f"{conv['p_b']*100:.1f}% | Rs {prim['mean_b']:.2f}")
    k3.metric("Primary p-value", f"{prim['p_value']:.5f}", "Significant" if res["is_statistically_significant"] else "Not Significant")
    k4.metric("Est. Monthly Incremental Impact", f"Rs {res['estimated_monthly_incremental_contribution']:,.0f}")

    st.success(f"**Experiment Winner:** {res['winner']} (95% CI for diff: [{prim['ci_low']:+.2f}, {prim['ci_high']:+.2f}])")

    comp_chart_df = pd.DataFrame(
        [
            {"Variant": res["control_name"], "Conversion %": conv["p_a"] * 100, "Contribution / Customer (Rs)": prim["mean_a"]},
            {"Variant": res["variant_name"], "Conversion %": conv["p_b"] * 100, "Contribution / Customer (Rs)": prim["mean_b"]},
        ]
    )
    a1, a2 = st.columns(2)
    with a1:
        fig = px.bar(comp_chart_df, x="Variant", y="Contribution / Customer (Rs)", color="Variant", text_auto=True)
        style_plotly_fig(fig, title=f"{res['name']} — Primary Metric (Contribution / Customer)")
        chart_with_export(
            fig,
            comp_chart_df,
            f"ab_exp_{eid}",
            "SYNTHETIC_DATA",
            "ab_bar",
            explanation="Compares average unit contribution per customer between Control and Variant—this is the primary winner criterion tested via Welch's t-test.",
        )
    with a2:
        fig_conv = px.bar(comp_chart_df, x="Variant", y="Conversion %", color="Variant", text_auto=".2f")
        style_plotly_fig(fig_conv, title=f"{res['name']} — Conversion Rate % (Secondary Check)")
        chart_with_export(
            fig_conv,
            comp_chart_df,
            f"ab_conv_{eid}",
            "SYNTHETIC_DATA",
            "ab_conv_bar",
            explanation=f"Evaluates conversion rate lift via two-proportion z-test (p={conv['p_value']}). Even if conversion rises, a variant loses if unit contribution drops.",
        )

    render_data_source_monitor_footer(sources_used=["Experiment Assignments & Events"])
