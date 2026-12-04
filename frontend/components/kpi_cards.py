"""
Reusable KPI cards with period deltas, sparklines, and header bar.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import text

from backend.database import get_engine
from frontend.theme import data_class_badge_html, get_theme, logo_html


def get_refresh_timestamps() -> Dict[str, str]:
    """Fetch last and next refresh timestamps in IST."""
    try:
        with get_engine(readonly=True).connect() as conn:
            row = conn.execute(
                text("SELECT finished_at, next_scheduled_at, status FROM refresh_history ORDER BY id DESC LIMIT 1")
            ).mappings().first()
        if row and row["finished_at"]:
            fin = pd.to_datetime(row["finished_at"])
            nxt = pd.to_datetime(row["next_scheduled_at"]) if row["next_scheduled_at"] else fin + timedelta(minutes=30)
            return {
                "last": fin.strftime("%H:%M IST"),
                "next": nxt.strftime("%H:%M IST"),
                "status": str(row["status"]),
            }
    except Exception:
        pass
    now = datetime.now()
    return {
        "last": now.strftime("%H:%M IST"),
        "next": (now + timedelta(minutes=30)).strftime("%H:%M IST"),
        "status": "READY",
    }


def render_header_bar(
    title: str,
    subtitle: str,
    company: Optional[str] = None,
    industry: Optional[str] = None,
    data_classes: Optional[List[str]] = None,
) -> None:
    """Render standardized Commerce360 header bar (Section 34)."""
    t = get_theme(company=company, industry=industry)
    logo = logo_html(company=company, size_px=44, industry=industry)
    ts = get_refresh_timestamps()
    badges = " ".join(data_class_badge_html(dc) for dc in (data_classes or ["HISTORICAL_DATASET", "SYNTHETIC_DATA"]))
    ind_chip = (
        f"<span class='c360-badge' style='color:{t['accent']};border-color:{t['accent']}66;'>"
        f"{industry}</span>"
        if industry
        else ""
    )

    st.markdown(
        f"""
        <div class='c360-header-bar'>
            <div style='display:flex;align-items:center;gap:14px;'>
                {logo}
                <div>
                    <div style='display:flex;align-items:center;gap:8px;flex-wrap:wrap;'>
                        <span style='font-family:Poppins,sans-serif;font-size:22px;font-weight:700;'>{title}</span>
                        {ind_chip}
                        {badges}
                    </div>
                    <div style='color:#8B95AD;font-size:13px;margin-top:2px;'>{subtitle}</div>
                </div>
            </div>
            <div style='text-align:right;font-family:JetBrains Mono,monospace;font-size:11px;color:#8B95AD;'>
                <div>Last refreshed: <span style='color:#E8ECF5;'>{ts['last']}</span></div>
                <div>Next refresh: <span style='color:#22C55E;'>{ts['next']}</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_about_page(summary: str, business_questions: Optional[List[str]] = None) -> None:
    """Render a consistent 'About This Page' banner explaining purpose and key questions answered."""
    q_html = ""
    if business_questions:
        chips = " ".join(
            f"<span class='c360-badge' style='color:#E8ECF5;background:#1A2440;margin-right:4px;'>{q}</span>"
            for q in business_questions
        )
        q_html = f"<div style='margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;'><span style='font-size:11px;color:#8B95AD;text-transform:uppercase;letter-spacing:.04em;'>Answers:</span> {chips}</div>"

    st.markdown(
        f"""
        <div class='c360-about'>
            <strong style='color:var(--accent);'>About This Page:</strong> {summary}
            {q_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_6_kpi_row(kpi: Dict[str, object], company: Optional[str] = None) -> None:
    """Render the 6 KPI cards with deltas and mini sparklines (Section 34 Row 1)."""
    t = get_theme(company)
    deltas = kpi.get("deltas", {})
    spark: pd.DataFrame = kpi.get("sparkline", pd.DataFrame())

    cards = [
        ("Total Orders / Rides", f"{kpi.get('total_orders', 0):,}", deltas.get("orders", 0.0), "%", True),
        ("Net Revenue", f"Rs {kpi.get('revenue', 0.0):,.0f}", deltas.get("revenue", 0.0), "%", True),
        ("Avg Order Value", f"Rs {kpi.get('aov', 0.0):,.0f}", deltas.get("aov", 0.0), "%", True),
        ("Growth % (Period)", f"{kpi.get('growth_pct', 0.0):+.1f}%", kpi.get("growth_pct", 0.0), "%", True),
        ("Avg Rating", f"{kpi.get('avg_rating', 0.0):.2f} / 5", deltas.get("rating", 0.0), " pts", True),
        ("Cancel / Return %", f"{kpi.get('cancel_return_pct', 0.0):.1f}%", deltas.get("cancel_return", 0.0), "%", False),
    ]

    cols = st.columns(6)
    for idx, (label, value, delta, unit, higher_is_good) in enumerate(cards):
        with cols[idx]:
            is_pos = (delta >= 0) if higher_is_good else (delta <= 0)
            arrow = "▲" if delta >= 0 else "▼"
            d_color = "#22C55E" if is_pos else "#EF4444"
            st.markdown(
                f"""
                <div class='c360-card' style='padding:14px;'>
                    <div class='c360-kpi-label'>{label}</div>
                    <div class='c360-kpi-value' style='font-size:24px;'>{value}</div>
                    <div style='font-size:12px;color:{d_color};font-weight:600;'>
                        {arrow} {delta:+.1f}{unit} vs prev
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if isinstance(spark, pd.DataFrame) and not spark.empty and idx in (0, 1):
                y_col = "orders" if idx == 0 else "revenue"
                fig = go.Figure(
                    go.Scatter(
                        x=spark["txn_date"],
                        y=spark[y_col],
                        mode="lines",
                        line=dict(color=t["accent"], width=2),
                        fill="tozeroy",
                        fillcolor=f"{t['accent']}22",
                    )
                )
                fig.update_layout(
                    height=52,
                    margin=dict(l=0, r=0, t=2, b=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(visible=False),
                    yaxis=dict(visible=False),
                    showlegend=False,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key=f"spark_{company}_{idx}_{label}")
