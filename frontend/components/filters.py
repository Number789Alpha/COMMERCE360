"""
Reusable filter controls for Commerce360 pages.
"""
from __future__ import annotations

from typing import Dict, Optional

import streamlit as st

import config
from database.taxonomy.taxonomy import INDIA_STATES_AND_UTS, TAXONOMY


def render_top_filters(
    key_prefix: str,
    fixed_industry: Optional[str] = None,
    fixed_company: Optional[str] = None,
    show_peer_compare: bool = False,
) -> Dict[str, Optional[str]]:
    """Render standardized top filter bar: state, city, industry, company, category, period, peer."""
    if fixed_company:
        num_cols = 5 if show_peer_compare else 4
    else:
        num_cols = 5 if fixed_industry else 6
    cols = st.columns(num_cols)

    states = ["All"] + sorted([s[0] for s in INDIA_STATES_AND_UTS])
    with cols[0]:
        state = st.selectbox("State / UT", states, key=f"{key_prefix}_state")

    cities = ["All"] + [str(c["city"]) for c in config.INDIAN_CITIES if state == "All" or c["state"] == state]
    with cols[1]:
        city = st.selectbox("City", cities, key=f"{key_prefix}_city")

    col_idx = 2
    if fixed_industry:
        industry = fixed_industry
    else:
        with cols[col_idx]:
            industry = st.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key=f"{key_prefix}_ind")
        col_idx += 1

    if fixed_company:
        company = fixed_company
    else:
        if industry != "All":
            comp_opts = ["All"] + config.INDUSTRY_COMPANIES[industry]
        else:
            comp_opts = ["All"] + [c for comps in config.INDUSTRY_COMPANIES.values() for c in comps]
        with cols[col_idx]:
            company = st.selectbox("Company", comp_opts, key=f"{key_prefix}_comp")
        col_idx += 1

    cats = ["All"] + (list(TAXONOMY[industry].keys()) if industry != "All" else [])
    with cols[col_idx]:
        category = st.selectbox("Category", cats, key=f"{key_prefix}_cat")
    col_idx += 1

    with cols[col_idx]:
        period = st.selectbox("Period", ["7d", "30d", "3m", "6m", "1y"], index=1, key=f"{key_prefix}_per")
    col_idx += 1

    peer = None
    if show_peer_compare and fixed_industry and col_idx < num_cols:
        peers = [c for c in config.INDUSTRY_COMPANIES[fixed_industry] if c != fixed_company]
        with cols[col_idx]:
            peer = st.selectbox("Compare with Peer", ["All Peers"] + peers, key=f"{key_prefix}_peer")

    return {
        "state_name": None if state == "All" else state,
        "city_name": None if city == "All" else city,
        "industry": None if industry == "All" else industry,
        "company": None if company == "All" else company,
        "category": None if category == "All" else category,
        "period": period,
        "peer": None if peer in (None, "All Peers") else peer,
    }
