"""
Module 16: Dedicated A/B Testing Laboratory Page (All sections visible on screen with full explanations)
- Section 1: Complete Step-by-Step A/B Testing Methodology & Formulas
- Section 2: Live Experiment Results & Statistical Verdict (95% CI Error Bars + Primary vs Secondary Metric)
- Section 3: Sample Size & Duration Planner (with MDE Sensitivity Curve)
- Section 4: Interactive Custom A/B Test Calculator (with Visual Comparison)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics.ab_testing import (
    analyze_experiment,
    calculate_required_sample_size,
    list_experiments,
    two_proportion_z_test,
)
from frontend.components.charts import chart_with_export
from frontend.components.data_monitor import render_data_source_monitor_footer
from frontend.components.kpi_cards import render_about_page, render_header_bar
from frontend.theme import apply_company_theme, style_plotly_fig


def render_ab_testing_lab() -> None:
    """Module 16: Comprehensive standalone A/B Testing Laboratory explaining every concept & calculation."""
    apply_company_theme(st, company=None, industry="A/B Testing")
    render_header_bar(
        title="A/B Testing Laboratory",
        subtitle="Controlled experimentation, statistical significance, confidence intervals & contribution-first decisions",
        data_classes=["SYNTHETIC_DATA"],
    )
    render_about_page(
        "Evaluates pricing, free-delivery thresholds, checkout redesigns, and driver-incentive experiments using rigorous "
        "frequentist hypothesis testing. Crucially, experiment winners are decided strictly by unit economics "
        "(Contribution per Customer), not vanity metrics like raw order count or conversion rate alone.",
        business_questions=[
            "Does a 20% discount beat 10% on net contribution per customer?",
            "How many users and days do we need before calling a winner?",
            "Is the observed lift statistically significant (p < 0.05) and practically worth shipping?",
        ],
    )

    # ------------------------------------------------------------------
    # SECTION 1: Complete Step-by-Step Guide (Always Visible)
    # ------------------------------------------------------------------
    st.markdown("### 1. Complete Guide: How A/B Testing Works in Commerce360")
    st.caption(
        "Every experiment follows a disciplined 4-step statistical workflow so promotional or product changes "
        "never scale on misleading vanity uplifts."
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(
        "<div class='c360-card' style='padding:14px;min-height:175px;'>"
        "<div style='color:#4F8CFF;font-weight:700;font-size:12px;'>STEP 1 · HYPOTHESIS & RANDOM SPLIT</div>"
        "<div style='font-size:12.5px;margin-top:6px;line-height:1.5;'>"
        "Traffic is split randomly 50/50 into <b>Control (A)</b> and <b>Variant (B)</b>.<br>"
        "<b>Null (H₀):</b> No difference in Contribution/Customer.<br>"
        "<b>Alternative (H₁):</b> Meaningful lift at α = 0.05 & Power = 80%."
        "</div></div>",
        unsafe_allow_html=True,
    )
    m2.markdown(
        "<div class='c360-card' style='padding:14px;min-height:175px;'>"
        "<div style='color:#4F8CFF;font-weight:700;font-size:12px;'>STEP 2 · TWO-PROPORTION Z-TEST</div>"
        "<div style='font-size:12.5px;margin-top:6px;line-height:1.5;'>"
        "Evaluates binary <b>Conversion Rate</b> (orders ÷ visitors). Computes pooled z-score, two-tailed "
        "p-value, and Wald 95% CI.<br><i>Used as a secondary diagnostic check, not the final winner rule.</i>"
        "</div></div>",
        unsafe_allow_html=True,
    )
    m3.markdown(
        "<div class='c360-card' style='padding:14px;min-height:175px;'>"
        "<div style='color:#4F8CFF;font-weight:700;font-size:12px;'>STEP 3 · WELCH'S T-TEST (PRIMARY)</div>"
        "<div style='font-size:12.5px;margin-top:6px;line-height:1.5;'>"
        "Tests continuous <b>Contribution per Customer (Rs)</b> without assuming equal variance between A and B. "
        "Outputs t-statistic, p-value, and 95% confidence bounds for the mean lift."
        "</div></div>",
        unsafe_allow_html=True,
    )
    m4.markdown(
        "<div class='c360-card' style='padding:14px;min-height:175px;'>"
        "<div style='color:#22C55E;font-weight:700;font-size:12px;'>STEP 4 · PRACTICAL SIGNIFICANCE</div>"
        "<div style='font-size:12.5px;margin-top:6px;line-height:1.5;'>"
        "A variant wins only when <b>p &lt; 0.05</b> AND lift exceeds the minimum Rs/customer threshold. "
        "Example: a 20% discount can boost conversion yet lose to 10% on net contribution."
        "</div></div>",
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------
    # SECTION 2: Live Experiment Results & Statistical Verdict
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 2. Live Experiment Results & Statistical Verdict")
    exps = list_experiments()
    if exps.empty:
        st.info("No experiments configured.")
    else:
        sel_name = st.radio(
            "Select Commerce360 Experiment to Inspect",
            exps["name"].tolist(),
            horizontal=True,
            key="ab_exp_sel",
        )
        exp_meta = exps[exps["name"] == sel_name].iloc[0]
        eid = int(exp_meta["id"])
        practical_min = st.slider(
            "Practical Significance Threshold (Minimum Lift in Rs / Customer)",
            0.5,
            15.0,
            2.0,
            0.5,
            key="ab_min_lift",
        )
        res = analyze_experiment(eid, practical_min_lift=practical_min)

        if "error" in res:
            st.error(res["error"])
        else:
            st.markdown(
                f"<div class='c360-card' style='padding:14px;margin-bottom:14px;'>"
                f"<div style='font-size:12px;color:#8B95AD;text-transform:uppercase;'>{exp_meta['industry']} · {exp_meta['company']} · Status: {exp_meta['status'].upper()} · α={exp_meta['alpha']} · Power={exp_meta['power']}</div>"
                f"<div style='font-size:15px;font-weight:600;margin:6px 0;'>Hypothesis: {res['hypothesis']}</div>"
                f"<div style='font-size:12.5px;color:#CBD5E1;'>Primary Decision Metric: <code>{res['primary_metric']}</code> (Randomised Sample: Control n={res['n_control']}, Variant n={res['n_variant']})</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            conv = res["conversion_test"]
            prim = res["primary_metric_test"]

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Control (Conv | Contrib)", f"{conv['p_a']*100:.1f}% | Rs {prim['mean_a']:.2f}")
            k2.metric("Variant (Conv | Contrib)", f"{conv['p_b']*100:.1f}% | Rs {prim['mean_b']:.2f}")
            k3.metric(
                "Primary p-value (Welch t)",
                f"{prim['p_value']:.5f}",
                "Statistically Significant" if res["is_statistically_significant"] else "Not Significant",
            )
            k4.metric("Est. Monthly Impact", f"Rs {res['estimated_monthly_incremental_contribution']:,.0f}")

            verdict_msg = (
                f"**Recommended Winner:** `{res['winner']}` — Lift of **Rs {prim['diff']:+.2f}/customer** "
                f"(95% CI: `[{prim['ci_low']:+.2f}, {prim['ci_high']:+.2f}]`, t={prim['t_stat']}). "
                f"Practical significance check (>= Rs {practical_min:.1f}): "
                f"**{'PASSED' if res['is_practically_significant'] else 'NOT MET'}**."
            )
            if res["is_statistically_significant"] and prim["diff"] > 0:
                st.success(verdict_msg)
            elif res["is_statistically_significant"] and prim["diff"] < 0:
                st.warning(verdict_msg + " Notice: Control wins because higher conversion did not offset discount cost!")
            else:
                st.info(verdict_msg)

            comp_chart_df = pd.DataFrame(
                [
                    {
                        "Variant": res["control_name"],
                        "Conversion %": round(conv["p_a"] * 100, 2),
                        "Contribution / Customer (Rs)": prim["mean_a"],
                        "CI95 Half-Width": round(1.96 * prim.get("se_a", 0.0), 2),
                    },
                    {
                        "Variant": res["variant_name"],
                        "Conversion %": round(conv["p_b"] * 100, 2),
                        "Contribution / Customer (Rs)": prim["mean_b"],
                        "CI95 Half-Width": round(1.96 * prim.get("se_b", 0.0), 2),
                    },
                ]
            )

            a1, a2 = st.columns(2)
            with a1:
                fig = go.Figure(
                    go.Bar(
                        x=comp_chart_df["Variant"],
                        y=comp_chart_df["Contribution / Customer (Rs)"],
                        error_y=dict(type="data", array=comp_chart_df["CI95 Half-Width"], visible=True, color="#E8ECF5"),
                        marker_color=["#6B7694", "#4F8CFF"],
                        text=comp_chart_df["Contribution / Customer (Rs)"].apply(lambda v: f"Rs {v:.2f}"),
                        textposition="auto",
                    )
                )
                style_plotly_fig(fig, title=f"{res['name']} — Primary Metric (±95% CI)")
                chart_with_export(
                    fig,
                    comp_chart_df,
                    f"ab_primary_{eid}",
                    "SYNTHETIC_DATA",
                    "ab_bar",
                    explanation=(
                        "Compares average unit contribution per customer between Control and Variant with 95% confidence error bars. "
                        "Commerce360 selects the experiment winner solely on this primary economic metric."
                    ),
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
                    explanation=(
                        f"Evaluates order conversion rate lift via a two-proportion z-test (z={conv['z_stat']}, p={conv['p_value']}). "
                        "Used as a secondary diagnostic—a variant with higher conversion still loses if discount cost shrinks contribution."
                    ),
                )

            st.markdown("#### All Configured Experiments Overview")
            st.dataframe(exps, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # SECTION 3: Sample Size & Duration Planner
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 3. Experiment Sample Size & Duration Planner")
    st.caption(
        "Always size an experiment before launch so you know the exact sample and run duration required to detect "
        "your Minimum Detectable Effect (MDE) at 80% statistical power."
    )
    s1, s2, s3, s4 = st.columns(4)
    base_r = s1.number_input("Baseline Conversion Rate", 0.01, 0.90, 0.14, 0.01, key="ss_base")
    mde = s2.number_input("Relative MDE (e.g. 0.15 = +15%)", 0.02, 0.50, 0.15, 0.01, key="ss_mde")
    alpha_in = s3.radio("Significance Level (α)", [0.01, 0.05, 0.10], index=1, horizontal=True, key="ss_alpha")
    daily_traf = s4.number_input("Daily Visitors (Total 50/50)", 100, 200000, 2500, 100, key="ss_traf")

    req_n = calculate_required_sample_size(base_r, mde, alpha=float(alpha_in), power=0.80)
    days_needed = max(1, int(np.ceil((req_n * 2) / daily_traf)))

    r1, r2, r3 = st.columns(3)
    r1.metric("Required Sample / Variant", f"{req_n:,}")
    r2.metric("Total Experiment Sample", f"{req_n * 2:,}")
    r3.metric("Estimated Run Duration", f"{days_needed} days")

    mde_grid = [0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30]
    curve_df = pd.DataFrame(
        [
            {
                "Relative MDE %": f"{int(m*100)}%",
                "Required Sample / Variant": calculate_required_sample_size(base_r, m, alpha=float(alpha_in)),
            }
            for m in mde_grid
        ]
    )
    fig_ss = px.line(curve_df, x="Relative MDE %", y="Required Sample / Variant", markers=True)
    style_plotly_fig(fig_ss, title=f"Sample Size Sensitivity Curve (Baseline={base_r*100:.0f}%, α={alpha_in}, Power=80%)")
    chart_with_export(
        fig_ss,
        curve_df,
        "ab_sample_size_curve",
        "STATISTICAL_POWER_PLANNER",
        "ab_ss_curve",
        explanation=(
            "Illustrates the inverse-square relationship between effect size and sample size: detecting a small 5% relative lift "
            "requires vastly more traffic than detecting a bold 25–30% lift."
        ),
    )

    # ------------------------------------------------------------------
    # SECTION 4: Interactive Custom A/B Test Calculator
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 4. Interactive Custom A/B Test Calculator")
    st.caption(
        "Enter your own Control vs Variant visitor and conversion counts to compute the exact two-proportion z-test, "
        "p-value, 95% confidence interval, and rollout recommendation."
    )
    c1, c2 = st.columns(2)
    with c1:
        n_a = st.number_input("Control Visitors", 50, 500000, 2000, 50, key="cust_na")
        conv_a = st.number_input("Control Conversions", 1, int(n_a), min(280, int(n_a)), 10, key="cust_ca")
    with c2:
        n_b = st.number_input("Variant Visitors", 50, 500000, 2000, 50, key="cust_nb")
        conv_b = st.number_input("Variant Conversions", 1, int(n_b), min(335, int(n_b)), 10, key="cust_cb")

    z_out = two_proportion_z_test(int(conv_a), int(n_a), int(conv_b), int(n_b), alpha=0.05)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Control Rate", f"{z_out['p_a']*100:.2f}%")
    m2.metric("Variant Rate", f"{z_out['p_b']*100:.2f}%", f"{z_out['diff']*100:+.2f} pp")
    m3.metric("Z-Statistic", f"{z_out['z_stat']:.3f}")
    m4.metric("p-value", f"{z_out['p_value']:.5f}", "Significant (p < 0.05)" if z_out["p_value"] < 0.05 else "Not Significant")

    calc_df = pd.DataFrame(
        [
            {"Group": "Control (A)", "Visitors": int(n_a), "Conversions": int(conv_a), "Conversion %": round(z_out["p_a"] * 100, 2)},
            {"Group": "Variant (B)", "Visitors": int(n_b), "Conversions": int(conv_b), "Conversion %": round(z_out["p_b"] * 100, 2)},
        ]
    )
    fig_calc = px.bar(calc_df, x="Group", y="Conversion %", color="Group", text_auto=".2f")
    style_plotly_fig(fig_calc, title="Custom Scenario: Control vs Variant Conversion Rate (%)")
    chart_with_export(
        fig_calc,
        calc_df,
        "ab_custom_calculator",
        "USER_INPUT_SIMULATION",
        "ab_custom_bar",
        explanation=(
            f"95% Confidence Interval for lift: [{z_out['ci_low']*100:+.2f} pp, {z_out['ci_high']*100:+.2f} pp] "
            f"(p={z_out['p_value']}). "
            + ("Statistically significant at α=0.05—validate unit margin before rollout." if z_out["p_value"] < 0.05 else "Not yet statistically significant—continue running or widen sample.")
        ),
    )

    render_data_source_monitor_footer(sources_used=["Experiment Assignments & Events", "SciPy Statistical Engine"])
