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
    cols = st.columns(5 if not show_peer_compare else 6)

    states = ["All"] + sorted([s[0] for s in INDIA_STATES_AND_UTS])
    with cols[0]:
        state = st.selectbox("State / UT", states, key=f"{key_prefix}_state")

    cities = ["All"] + [str(c["city"]) for c in config.INDIAN_CITIES if state == "All" or c["state"] == state]
    with cols[1]:
        city = st.selectbox("City", cities, key=f"{key_prefix}_city")

    if fixed_industry:
        industry = fixed_industry
        cats = ["All"] + list(TAXONOMY.get(industry, {}).keys())
    else:
        with cols[2]:
            industry = st.selectbox("Industry", ["All"] + list(config.INDUSTRY_COMPANIES.keys()), key=f"{key_prefix}_ind")
        cats = ["All"] + (list(TAXONOMY[industry].keys()) if industry != "All" else [])

    cat_col = cols[2] if fixed_industry else cols[3]
    with cat_col:
        category = st.selectbox("Category", cats, key=f"{key_prefix}_cat")

    per_col = cols[3] if fixed_industry else cols[4]
    with per_col:
        period = st.selectbox("Period", ["7d", "30d", "3m", "6m", "1y"], index=1, key=f"{key_prefix}_per")

    peer = None
    if show_peer_compare and fixed_industry:
        peers = [c for c in config.INDUSTRY_COMPANIES[fixed_industry] if c != fixed_company]
        with cols[4]:
            peer = st.selectbox("Compare with Peer", ["All Peers"] + peers, key=f"{key_prefix}_peer")

    return {
        "state_name": None if state == "All" else state,
        "city_name": None if city == "All" else city,
        "industry": None if industry == "All" else industry,
        "company": fixed_company,
        "category": None if category == "All" else category,
        "period": period,
        "peer": None if peer in (None, "All Peers") else peer,
    }
