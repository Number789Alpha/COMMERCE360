"""
Data Source Monitor & Mandatory Trademark/Honesty Footer (Section 22, 34, 35).
"""
from __future__ import annotations

from typing import List, Optional

import pandas as pd
import streamlit as st
from sqlalchemy import text

from backend.database import get_engine
from frontend.theme import data_class_badge_html


def render_data_source_monitor_footer(
    sources_used: Optional[List[str]] = None,
    limitations: Optional[str] = None,
) -> None:
    """Render Data Source Monitor strip + trademark & honesty disclaimer on every page."""
    try:
        with get_engine(readonly=True).connect() as conn:
            src_df = pd.read_sql(
                text("SELECT name, source_type, data_class, status, refresh_frequency FROM data_sources"),
                conn,
            )
    except Exception:
        src_df = pd.DataFrame()

    st.markdown("---")
    st.markdown("#### Data Source Monitor")
    if not src_df.empty:
        cols = st.columns(4)
        feed_buckets = [
            ("Live Public APIs", src_df[src_df["source_type"] == "public_api"], "PUBLIC_DATA"),
            ("Historical Datasets", src_df[src_df["source_type"].isin(["dataset", "replay"])], "HISTORICAL_DATASET"),
            ("Demo Event Simulator", src_df[src_df["source_type"] == "simulator"], "SYNTHETIC_DATA"),
            ("Authorised Merchant APIs", pd.DataFrame(), "REAL_API"),
        ]
        for idx, (label, sub, dc) in enumerate(feed_buckets):
            with cols[idx]:
                status_txt = f"{len(sub)} Active" if not sub.empty else "Awaiting integration"
                badge = data_class_badge_html(dc)
                st.markdown(
                    f"<div class='c360-card' style='padding:12px;'>"
                    f"<div class='c360-kpi-label'>{label}</div>"
                    f"<div style='margin:6px 0;font-weight:600;'>{status_txt}</div>"
                    f"{badge}</div>",
                    unsafe_allow_html=True,
                )

    if sources_used:
        st.caption(f"**Sources used on this view:** {', '.join(sources_used)}")
    if limitations:
        st.caption(f"**Limitations:** {limitations}")

    st.markdown(
        """
        <div class='c360-footer'>
            <strong>Data Honesty Notice:</strong> Live demonstration data is simulated and replayed from public datasets;
            the platform is built so authorised APIs can be plugged in through the same ingestion layer.<br/>
            Company names and logos are trademarks of their respective owners and are used for identification only.
            Commerce360 is an independent portfolio project, not affiliated with or endorsed by these companies.
        </div>
        """,
        unsafe_allow_html=True,
    )
