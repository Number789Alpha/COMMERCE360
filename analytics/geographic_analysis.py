"""
Geographic Intelligence Engine (Section 6):
- Covers all 28 States and 8 Union Territories + City drill-down
- Enforces minimum sample size per region; flags low-coverage regions
- Coverage-gap analysis
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from sqlalchemy import text

import config
from analytics.kpi_engine import load_unified_transactions, resolve_period_dates
from backend.database import get_engine


def get_state_intelligence(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    category: Optional[str] = None,
    period: str = "30d",
    min_sample_size: int = config.MIN_REGION_SAMPLE_SIZE,
) -> pd.DataFrame:
    """Return state/UT-level KPIs joined against all 36 Indian states & UTs with low-coverage flags."""
    cur_s, cur_e, prev_s, prev_e = resolve_period_dates(period)
    df_all = load_unified_transactions(
        industry=industry,
        company=company,
        category=category,
        start_date=prev_s,
        end_date=cur_e,
    )

    with get_engine(readonly=True).connect() as conn:
        locs = pd.read_sql(
            text(
                "SELECT DISTINCT state_name, state_code, location_type, region, "
                "AVG(latitude) AS latitude, AVG(longitude) AS longitude "
                "FROM locations GROUP BY state_name, state_code, location_type, region"
            ),
            conn,
        )

    if df_all.empty:
        locs["total_orders"] = 0
        locs["revenue"] = 0.0
        locs["aov"] = 0.0
        locs["avg_rating"] = 0.0
        locs["growth_pct"] = 0.0
        locs["is_low_coverage"] = True
        locs["coverage_status"] = "No Data"
        locs["data_class"] = "SYNTHETIC_DATA"
        return locs

    cur = df_all[(df_all["txn_date"] >= cur_s) & (df_all["txn_date"] <= cur_e)]
    prev = df_all[(df_all["txn_date"] >= prev_s) & (df_all["txn_date"] <= prev_e)]

    cur_agg = (
        cur.groupby("state_name", as_index=False)
        .agg(
            total_orders=("txn_ref", "count"),
            revenue=("net_amount", "sum"),
            aov=("net_amount", "mean"),
            avg_rating=("rating", "mean"),
            data_class=("data_class", lambda s: s.mode().iloc[0] if not s.mode().empty else "SYNTHETIC_DATA"),
        )
    )
    prev_rev = prev.groupby("state_name")["net_amount"].sum().to_dict()

    merged = locs.merge(cur_agg, on="state_name", how="left")
    merged["total_orders"] = merged["total_orders"].fillna(0).astype(int)
    merged["revenue"] = merged["revenue"].fillna(0.0).round(2)
    merged["aov"] = merged["aov"].fillna(0.0).round(2)
    merged["avg_rating"] = merged["avg_rating"].fillna(0.0).round(2)
    merged["data_class"] = merged["data_class"].fillna("SYNTHETIC_DATA")

    def _growth(row):
        pr = prev_rev.get(row["state_name"], 0.0)
        if pr <= 0:
            return 0.0
        return round(((row["revenue"] - pr) / pr) * 100.0, 2)

    merged["growth_pct"] = merged.apply(_growth, axis=1)
    merged["is_low_coverage"] = merged["total_orders"] < min_sample_size
    merged["coverage_status"] = np.where(
        merged["total_orders"] == 0,
        "No Data",
        np.where(merged["is_low_coverage"], f"Low Sample (<{min_sample_size})", "Sufficient Coverage"),
    )
    return merged.sort_values("revenue", ascending=False).reset_index(drop=True)


def get_city_drilldown(
    state_name: Optional[str] = None,
    industry: Optional[str] = None,
    company: Optional[str] = None,
    period: str = "30d",
) -> pd.DataFrame:
    """City-level drilldown metrics."""
    cur_s, cur_e, _, _ = resolve_period_dates(period)
    df = load_unified_transactions(
        industry=industry,
        company=company,
        state_name=state_name,
        start_date=cur_s,
        end_date=cur_e,
    )
    if df.empty:
        return pd.DataFrame()
    grp = (
        df.groupby(["state_name", "city_name"], as_index=False)
        .agg(
            orders=("txn_ref", "count"),
            revenue=("net_amount", "sum"),
            aov=("net_amount", "mean"),
            avg_rating=("rating", "mean"),
            cancel_pct=("is_cancelled", lambda s: float(s.astype(bool).mean() * 100.0)),
            data_class=("data_class", lambda s: s.mode().iloc[0] if not s.mode().empty else "SYNTHETIC_DATA"),
        )
        .sort_values("revenue", ascending=False)
    )
    grp["is_low_coverage"] = grp["orders"] < max(10, config.MIN_REGION_SAMPLE_SIZE // 2)
    return grp.round(2)


GEOJSON_STATE_NAME_MAP = {
    "Andaman and Nicobar Islands": "Andaman & Nicobar",
    "Jammu and Kashmir": "Jammu & Kashmir",
}


def to_geojson_state_name(state_name: str) -> str:
    """Map Commerce360 canonical state name to DataMeet GeoJSON ST_NM property."""
    return GEOJSON_STATE_NAME_MAP.get(state_name, state_name)


def get_dominant_platform_by_state(
    industry: Optional[str] = None,
    category: Optional[str] = None,
    period: str = "30d",
    min_sample_size: int = config.MIN_REGION_SAMPLE_SIZE,
) -> pd.DataFrame:
    """
    Compute the leading (most-used) platform per State/UT and its usage share %
    within the selected industry and optional category.
    """
    cur_s, cur_e, _, _ = resolve_period_dates(period)
    df = load_unified_transactions(
        industry=industry,
        category=category,
        start_date=cur_s,
        end_date=cur_e,
    )

    with get_engine(readonly=True).connect() as conn:
        locs = pd.read_sql(
            text(
                "SELECT DISTINCT state_name, state_code, location_type, region, "
                "AVG(latitude) AS latitude, AVG(longitude) AS longitude "
                "FROM locations GROUP BY state_name, state_code, location_type, region"
            ),
            conn,
        )

    rows = []
    if not df.empty:
        state_company = (
            df.groupby(["state_name", "company"], as_index=False)
            .agg(
                orders=("txn_ref", "count"),
                revenue=("net_amount", "sum"),
                data_class=("data_class", lambda s: s.mode().iloc[0] if not s.mode().empty else "SYNTHETIC_DATA"),
            )
        )
        state_totals = state_company.groupby("state_name")["orders"].transform("sum")
        state_company["share_pct"] = np.where(state_totals > 0, (state_company["orders"] / state_totals) * 100.0, 0.0)
        state_company = state_company.sort_values(["state_name", "orders", "revenue"], ascending=[True, False, False])

        for st_name, grp in state_company.groupby("state_name"):
            total_ord = int(grp["orders"].sum())
            total_rev = float(grp["revenue"].sum())
            top = grp.iloc[0]
            top3 = " | ".join(
                f"{r['company']} {r['share_pct']:.1f}%"
                for _, r in grp.head(3).iterrows()
            )
            rows.append(
                {
                    "state_name": st_name,
                    "dominant_company": str(top["company"]),
                    "dominant_orders": int(top["orders"]),
                    "dominant_share_pct": round(float(top["share_pct"]), 1),
                    "total_orders": total_ord,
                    "revenue": round(total_rev, 2),
                    "peer_breakdown": top3,
                    "data_class": str(top["data_class"]),
                }
            )

    agg_df = pd.DataFrame(rows)
    if agg_df.empty:
        merged = locs.copy()
        merged["dominant_company"] = "No Data"
        merged["dominant_orders"] = 0
        merged["dominant_share_pct"] = 0.0
        merged["total_orders"] = 0
        merged["revenue"] = 0.0
        merged["peer_breakdown"] = "No transactions in selected filter"
        merged["data_class"] = "SYNTHETIC_DATA"
    else:
        merged = locs.merge(agg_df, on="state_name", how="left")
        merged["dominant_company"] = merged["dominant_company"].fillna("No Data")
        merged["dominant_orders"] = merged["dominant_orders"].fillna(0).astype(int)
        merged["dominant_share_pct"] = merged["dominant_share_pct"].fillna(0.0).round(1)
        merged["total_orders"] = merged["total_orders"].fillna(0).astype(int)
        merged["revenue"] = merged["revenue"].fillna(0.0).round(2)
        merged["peer_breakdown"] = merged["peer_breakdown"].fillna("No transactions in selected filter")
        merged["data_class"] = merged["data_class"].fillna("SYNTHETIC_DATA")

    merged["geojson_state_name"] = merged["state_name"].apply(to_geojson_state_name)
    merged["is_low_coverage"] = merged["total_orders"] < min_sample_size
    merged["coverage_status"] = np.where(
        merged["total_orders"] == 0,
        "No Data",
        np.where(merged["is_low_coverage"], f"Low Sample (<{min_sample_size})", "Sufficient Coverage"),
    )
    return merged.sort_values(["total_orders", "dominant_share_pct"], ascending=[False, False]).reset_index(drop=True)
