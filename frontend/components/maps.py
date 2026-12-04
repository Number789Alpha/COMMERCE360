"""
India Geographic Intelligence visuals (28 states + 8 UTs, DataMeet GeoJSON choropleth,
platform-dominance color map, and low-coverage flagging).
"""
from __future__ import annotations

import json
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
from analytics.geographic_analysis import to_geojson_state_name
from frontend.components.charts import chart_with_export
from frontend.theme import COMPANY_THEME, get_theme, style_plotly_fig


@st.cache_data
def load_india_geojson() -> Optional[dict]:
    """Load simplified DataMeet India States & UTs GeoJSON if available."""
    path = config.EXTERNAL_DATA_DIR / "india_states.geojson"
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _apply_india_geo_layout(fig: go.Figure) -> None:
    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="#0B1020",
    )


def render_india_platform_dominance_map(
    dom_df: pd.DataFrame,
    title: str = "India Platform Dominance Map (Leading Platform Color & Usage %)",
    key: str = "india_dom_map",
) -> None:
    """
    Color each Indian State/UT by its most-used platform's brand color
    and display exact usage share % and peer split on hover.
    """
    if dom_df.empty:
        st.info("No state-level platform data available for the selected filters.")
        return

    geojson = load_india_geojson()
    fig = go.Figure()

    if geojson is not None and "geojson_state_name" in dom_df.columns:
        # Group by dominant platform so each platform gets its exact brand color & legend item
        present_companies = [
            c for c in dom_df["dominant_company"].unique().tolist()
            if c != "No Data"
        ]
        # Order companies nicely by count of leading states descending
        counts = dom_df["dominant_company"].value_counts().to_dict()
        present_companies.sort(key=lambda c: counts.get(c, 0), reverse=True)

        for cname in present_companies:
            sub = dom_df[dom_df["dominant_company"] == cname]
            brand_color = COMPANY_THEME.get(cname, {}).get("accent", "#4F8CFF")
            hover_texts = sub.apply(
                lambda r: (
                    f"<b>{r['state_name']}</b> ({r['location_type']})<br>"
                    f"<b>Leading: {r['dominant_company']} ({r['dominant_share_pct']:.1f}%)</b><br>"
                    f"Peer Mix: {r['peer_breakdown']}<br>"
                    f"Orders/Rides: {int(r['total_orders'])} | Revenue: Rs {r['revenue']:,.0f}<br>"
                    f"Coverage: {r['coverage_status']} | [{r['data_class']}]"
                ),
                axis=1,
            )
            fig.add_trace(
                go.Choropleth(
                    geojson=geojson,
                    locations=sub["geojson_state_name"],
                    featureidkey="properties.ST_NM",
                    z=[1] * len(sub),
                    colorscale=[[0, brand_color], [1, brand_color]],
                    showscale=False,
                    text=hover_texts,
                    hoverinfo="text",
                    marker=dict(line=dict(color="#0B1020", width=1.2)),
                    name=f"{cname} ({len(sub)} states)",
                    showlegend=True,
                )
            )

        no_data = dom_df[dom_df["dominant_company"] == "No Data"]
        if not no_data.empty:
            fig.add_trace(
                go.Choropleth(
                    geojson=geojson,
                    locations=no_data["geojson_state_name"],
                    featureidkey="properties.ST_NM",
                    z=[1] * len(no_data),
                    colorscale=[[0, "#1A2440"], [1, "#1A2440"]],
                    showscale=False,
                    text=no_data.apply(
                        lambda r: f"<b>{r['state_name']}</b><br>No transactions in selected filter",
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(line=dict(color="#26314F", width=1.0)),
                    name=f"No Data ({len(no_data)})",
                    showlegend=True,
                )
            )
        _apply_india_geo_layout(fig)
    else:
        # Fallback if GeoJSON is absent
        for cname, sub in dom_df.groupby("dominant_company"):
            brand_color = COMPANY_THEME.get(cname, {}).get("accent", "#6B7694")
            fig.add_trace(
                go.Scattergeo(
                    lat=sub["latitude"],
                    lon=sub["longitude"],
                    text=sub.apply(
                        lambda r: (
                            f"<b>{r['state_name']}</b><br>"
                            f"Leading: {r['dominant_company']} ({r['dominant_share_pct']:.1f}%)<br>"
                            f"{r['peer_breakdown']}"
                        ),
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(
                        size=sub["dominant_share_pct"].clip(lower=18) * 0.45,
                        color=brand_color,
                        line=dict(width=1, color="#E8ECF5"),
                    ),
                    name=cname,
                )
            )
        fig.update_geos(
            scope="asia",
            center=dict(lat=22.5, lon=80.0),
            projection_scale=4.2,
            showland=True,
            landcolor="#121A2F",
            bgcolor="#0B1020",
        )

    style_plotly_fig(fig, title=title)
    fig.update_layout(
        height=470,
        margin=dict(l=0, r=0, t=46, b=0),
        legend=dict(
            title=dict(text="Leading Platform"),
            orientation="v",
            x=0.01,
            y=0.98,
            bgcolor="rgba(18,26,47,0.88)",
            bordercolor="#26314F",
            borderwidth=1,
        ),
    )
    chart_with_export(
        fig,
        dom_df[["state_name", "location_type", "dominant_company", "dominant_share_pct", "total_orders", "revenue", "peer_breakdown", "coverage_status", "data_class"]],
        "india_platform_dominance",
        "HISTORICAL_DATASET / SYNTHETIC_DATA (State-wise dominant platform %)",
        key=key,
        explanation=(
            "Each Indian State/UT is shaded with the brand color of the #1 most-used platform in that region "
            "for the active filters. Hover over any state to inspect the leader's exact usage share % and top-3 peer split."
        ),
    )


def render_india_geo_map(
    state_df: pd.DataFrame,
    company: Optional[str] = None,
    metric: str = "revenue",
    key: str = "india_geo",
) -> None:
    """Render interactive India choropleth highlighting state/UT performance and flagging low-coverage regions."""
    if state_df.empty:
        st.info("No geographic data available.")
        return

    t = get_theme(company)
    geojson = load_india_geojson()
    df_plot = state_df.copy()
    df_plot["geojson_state_name"] = df_plot["state_name"].apply(to_geojson_state_name)
    sufficient = df_plot[~df_plot["is_low_coverage"]]
    low_cov = df_plot[df_plot["is_low_coverage"]]

    fig = go.Figure()
    if geojson is not None:
        if not sufficient.empty:
            fig.add_trace(
                go.Choropleth(
                    geojson=geojson,
                    locations=sufficient["geojson_state_name"],
                    featureidkey="properties.ST_NM",
                    z=sufficient[metric],
                    colorscale=[[0, "#1A2440"], [1, t["accent"]]],
                    colorbar=dict(title=metric.replace("_", " ").title()),
                    text=sufficient.apply(
                        lambda r: (
                            f"<b>{r['state_name']}</b> ({r['location_type']})<br>"
                            f"Orders: {int(r['total_orders'])} | Revenue: Rs {r['revenue']:,.0f}<br>"
                            f"Growth: {r['growth_pct']:+.1f}% | [{r['data_class']}]"
                        ),
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(line=dict(color="#0B1020", width=1.1)),
                    name="Sufficient Coverage",
                )
            )
        if not low_cov.empty:
            fig.add_trace(
                go.Choropleth(
                    geojson=geojson,
                    locations=low_cov["geojson_state_name"],
                    featureidkey="properties.ST_NM",
                    z=[1] * len(low_cov),
                    colorscale=[[0, "#33291A"], [1, "#33291A"]],
                    showscale=False,
                    text=low_cov.apply(
                        lambda r: (
                            f"<b>{r['state_name']}</b> ({r['location_type']})<br>"
                            f"LOW SAMPLE FLAG: {int(r['total_orders'])} txns<br>"
                            f"Status: {r['coverage_status']}"
                        ),
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(line=dict(color="#F59E0B", width=1.4)),
                    name="Low Sample / Coverage Gap",
                )
            )
        _apply_india_geo_layout(fig)
    else:
        if not sufficient.empty:
            fig.add_trace(
                go.Scattergeo(
                    lat=sufficient["latitude"],
                    lon=sufficient["longitude"],
                    text=sufficient.apply(
                        lambda r: (
                            f"<b>{r['state_name']}</b> ({r['location_type']})<br>"
                            f"Orders: {int(r['total_orders'])} | Revenue: Rs {r['revenue']:,.0f}<br>"
                            f"Growth: {r['growth_pct']:+.1f}% | [{r['data_class']}]"
                        ),
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(
                        size=sufficient["total_orders"].clip(lower=10).pow(0.45) * 3.2,
                        color=sufficient[metric],
                        colorscale=[[0, "#1A2440"], [1, t["accent"]]],
                        line=dict(width=1, color="#E8ECF5"),
                        showscale=True,
                        colorbar=dict(title=metric.replace("_", " ").title()),
                    ),
                    name="Sufficient Coverage",
                )
            )
        if not low_cov.empty:
            fig.add_trace(
                go.Scattergeo(
                    lat=low_cov["latitude"],
                    lon=low_cov["longitude"],
                    text=low_cov.apply(
                        lambda r: (
                            f"<b>{r['state_name']}</b> ({r['location_type']})<br>"
                            f"LOW SAMPLE FLAG: {int(r['total_orders'])} txns (< threshold)<br>"
                            f"Status: {r['coverage_status']}"
                        ),
                        axis=1,
                    ),
                    hoverinfo="text",
                    marker=dict(
                        size=10,
                        color="#F59E0B",
                        symbol="diamond-open",
                        line=dict(width=2, color="#F59E0B"),
                    ),
                    name="Low Sample / Coverage Gap",
                )
            )
        fig.update_geos(
            scope="asia",
            center=dict(lat=22.5, lon=80.0),
            projection_scale=4.2,
            showland=True,
            landcolor="#121A2F",
            showocean=True,
            oceancolor="#0B1020",
            showcountries=True,
            countrycolor="#26314F",
            bgcolor="#0B1020",
        )

    style_plotly_fig(fig, company=company, title="India State & UT Coverage Map (28 States + 8 UTs)")
    fig.update_layout(height=440, margin=dict(l=0, r=0, t=44, b=0))
    chart_with_export(
        fig,
        state_df,
        "india_state_intelligence",
        "HISTORICAL_DATASET / SYNTHETIC_DATA (Low-coverage states flagged)",
        key=key,
        explanation=(
            "Choropleth intensity shows regional revenue across all 28 States and 8 UTs. "
            "Regions outlined in amber fall below the minimum sample threshold and are flagged as Low Sample."
        ),
    )
