"""
Reusable Plotly charts with Commerce360 dark template, graph explanations, source labels, and CSV export.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analytics.competitive_analysis import DIMENSIONS
from frontend.theme import COMPETITOR_PALETTE, get_theme, style_plotly_fig


def chart_with_export(
    fig: go.Figure,
    df: pd.DataFrame,
    export_name: str,
    source_label: str,
    key: str,
    explanation: str = "",
) -> None:
    """Render a Plotly chart with an explanatory takeaway box below it, source label, and CSV export."""
    st.plotly_chart(fig, use_container_width=True, key=key)
    if explanation:
        st.markdown(
            f"<div class='c360-chart-explain'><strong>What this graph explains:</strong> {explanation}</div>",
            unsafe_allow_html=True,
        )
    c1, c2 = st.columns([4, 1])
    with c1:
        st.caption(f"Source & Classification: {source_label}")
    with c2:
        if df is not None and not df.empty:
            st.download_button(
                "Export CSV",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name=f"{export_name}.csv",
                mime="text/csv",
                key=f"dl_{key}",
            )


def render_category_demand_bar(
    cat_df: pd.DataFrame,
    company: Optional[str] = None,
    period: str = "30d",
    key: str = "cat_cdi",
    explanation: str = (
        "Ranks categories on a 0–100 Category Demand Index combining order share (35%), growth (25%), "
        "repeat rate (20%), rating (10%), and margin (10%). Higher bars signal stronger combined consumer demand."
    ),
) -> None:
    """Horizontal bar of Category Demand Index (0-100) with order share %."""
    if cat_df.empty:
        st.info("No category data for selected filters.")
        return
    t = get_theme(company)
    plot_df = cat_df.sort_values("demand_index", ascending=True).tail(12)
    fig = go.Figure(
        go.Bar(
            x=plot_df["demand_index"],
            y=plot_df["category"],
            orientation="h",
            marker_color=t["accent"],
            text=[f"CDI {d:.1f} | Share {s:.1f}%" for d, s in zip(plot_df["demand_index"], plot_df["order_share_pct"])],
            textposition="auto",
        )
    )
    style_plotly_fig(fig, company=company, title=f"Category Demand Index (0-100) — Period: {period}")
    fig.update_layout(xaxis_title="Demand Index (0-100)", yaxis_title="Category", height=390)
    chart_with_export(
        fig,
        cat_df,
        f"category_demand_{period}",
        ", ".join(cat_df["data_class"].unique().tolist()),
        key=key,
        explanation=explanation,
    )


def render_forecast_chart(
    fc_res: dict,
    company: Optional[str] = None,
    key: str = "fc_chart",
) -> None:
    """Render actuals + forecast + 80%/95% confidence bands."""
    if not fc_res.get("sufficient_coverage"):
        st.warning(fc_res.get("reason", "Insufficient coverage for forecasting."))
        return
    t = get_theme(company)
    hist = fc_res["history_df"].tail(60)
    fc = fc_res["forecast_df"]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hist["date"],
            y=hist["actual"],
            mode="lines",
            name="Actuals",
            line=dict(color="#E8ECF5", width=2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=pd.concat([fc["date"], fc["date"][::-1]]),
            y=pd.concat([fc["upper_95"], fc["lower_95"][::-1]]),
            fill="toself",
            fillcolor=f"{t['accent']}1A",
            line=dict(color="rgba(0,0,0,0)"),
            name="95% Interval",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=pd.concat([fc["date"], fc["date"][::-1]]),
            y=pd.concat([fc["upper_80"], fc["lower_80"][::-1]]),
            fill="toself",
            fillcolor=f"{t['accent']}33",
            line=dict(color="rgba(0,0,0,0)"),
            name="80% Interval",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fc["date"],
            y=fc["forecast"],
            mode="lines+markers",
            name=f"Forecast ({fc_res['model_name']})",
            line=dict(color=t["accent"], width=2.5, dash="dash"),
        )
    )
    style_plotly_fig(
        fig,
        company=company,
        title=f"Demand Forecast ({fc_res['target_metric'].title()}, Horizon {fc_res['horizon_days']}d)",
    )
    fig.update_layout(xaxis_title="Date", yaxis_title=fc_res["target_metric"].title(), height=380)
    m = fc_res["metrics"]
    chart_with_export(
        fig,
        fc,
        "demand_forecast",
        f"ESTIMATED_METRIC | Model: {fc_res['model_name']} | Train: {fc_res['training_start']} to {fc_res['training_end']}",
        key=key,
        explanation=(
            f"Shows observed daily {fc_res['target_metric']} (solid line) followed by {fc_res['horizon_days']}-day "
            f"projections using {fc_res['model_name']} (dashed line) with 80% and 95% uncertainty bands. "
            f"Chronological holdout MAPE is {m['mape']}% (RMSE {m['rmse']})."
        ),
    )


def render_competitor_radar(
    radar_df: pd.DataFrame,
    focus_company: str,
    key: str = "comp_radar",
) -> None:
    """Radar chart highlighting focus company in its accent color and peers in muted greys."""
    if radar_df.empty:
        st.info("No competitive radar scores available.")
        return
    t = get_theme(focus_company)
    labels = [lbl for _, lbl in DIMENSIONS]
    cols = [col for col, _ in DIMENSIONS]

    fig = go.Figure()
    grey_idx = 0
    for _, row in radar_df.iterrows():
        cname = row["company"]
        vals = [float(row[c] or 0) for c in cols]
        is_focus = cname == focus_company
        color = t["accent"] if is_focus else COMPETITOR_PALETTE[grey_idx % len(COMPETITOR_PALETTE)]
        if not is_focus:
            grey_idx += 1
        fig.add_trace(
            go.Scatterpolar(
                r=vals + [vals[0]],
                theta=labels + [labels[0]],
                fill="toself" if is_focus else "none",
                fillcolor=f"{color}28" if is_focus else None,
                line=dict(color=color, width=3 if is_focus else 1.5),
                name=cname,
            )
        )
    style_plotly_fig(fig, company=focus_company, title=f"{focus_company} vs Industry Peers (10 Dimensions)")
    fig.update_layout(
        polar=dict(
            bgcolor="#121A2F",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#26314F"),
            angularaxis=dict(gridcolor="#26314F"),
        ),
        height=400,
    )
    chart_with_export(
        fig,
        radar_df,
        f"competitor_radar_{focus_company}",
        "ESTIMATED_METRIC",
        key=key,
        explanation=(
            f"Benchmarks {focus_company} (highlighted in brand accent) against direct peers within the same "
            "industry (muted grey) across 10 normalized 0–100 competitive dimensions."
        ),
    )
