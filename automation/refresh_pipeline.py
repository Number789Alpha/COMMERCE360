"""
Commerce360 30-Minute Automation Refresh Pipeline (Section 22 & Step 10):
1. Run event simulator (SYNTHETIC_DATA)
2. Run historical replay slice (HISTORICAL_DATASET)
3. Sync Open-Meteo live weather & Indian holidays (PUBLIC_DATA)
4. Recompute daily KPI snapshots & category performance
5. Record refresh_history with last/next refresh timestamps
One failed source never blocks the others.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from typing import Callable, Dict, List, Tuple

import config
from analytics.category_analysis import get_category_intelligence
from analytics.kpi_engine import load_unified_transactions
from backend.database import init_db, session_scope
from backend.models.orm import Category, CategoryPerformance, Company, DailyKpiSnapshot, Industry, RefreshHistory
from ingestion.public_sources.holidays import sync_indian_holidays
from ingestion.public_sources.weather import ingest_live_weather
from ingestion.replay.replay_job import run_replay_slice
from ingestion.synthetic.simulator import run_simulation_cycle


def _recompute_daily_snapshots() -> int:
    """Upsert today's daily_kpi_snapshots and category_performance."""
    today = date.today()
    df = load_unified_transactions(start_date=today - timedelta(days=1), end_date=today, readonly=False)
    if df.empty:
        return 0

    cat_df = get_category_intelligence(period="30d")
    updated = 0
    with session_scope(readonly=False) as session:
        ind_map = {i.name: i.id for i in session.query(Industry).all()}
        comp_map = {c.name: c.id for c in session.query(Company).all()}
        cat_map = {(c.industry_id, c.name): c.id for c in session.query(Category).all()}

        today_df = df[df["txn_date"] == today]
        for (ind_name, comp_name), grp in today_df.groupby(["industry", "company"]):
            ind_id = ind_map.get(ind_name)
            comp_id = comp_map.get(comp_name)
            if not ind_id or not comp_id:
                continue
            existing = (
                session.query(DailyKpiSnapshot)
                .filter_by(snapshot_date=today, company_id=comp_id, location_id=None)
                .first()
            )
            orders = int(len(grp))
            gross = float(grp["gross_amount"].sum())
            net = float(grp["net_amount"].sum())
            aov = net / orders if orders else 0.0
            rating = float(grp["rating"].dropna().mean()) if not grp["rating"].dropna().empty else 4.2
            cr = float(((grp["is_cancelled"].astype(bool)) | (grp["is_returned"].astype(bool))).mean())
            eta = float(grp["eta_minutes"].dropna().mean()) if not grp["eta_minutes"].dropna().empty else 25.0
            dclass = grp["data_class"].mode().iloc[0] if not grp["data_class"].mode().empty else "SYNTHETIC_DATA"

            if existing:
                existing.total_orders = orders
                existing.gross_revenue = round(gross, 2)
                existing.net_revenue = round(net, 2)
                existing.aov = round(aov, 2)
                existing.avg_rating = round(rating, 2)
                existing.cancellation_return_rate = round(cr, 4)
                existing.avg_delivery_or_eta_min = round(eta, 2)
            else:
                session.add(
                    DailyKpiSnapshot(
                        snapshot_date=today,
                        industry_id=ind_id,
                        company_id=comp_id,
                        location_id=None,
                        total_orders=orders,
                        gross_revenue=round(gross, 2),
                        net_revenue=round(net, 2),
                        aov=round(aov, 2),
                        avg_rating=round(rating, 2),
                        cancellation_return_rate=round(cr, 4),
                        avg_delivery_or_eta_min=round(eta, 2),
                        data_class=dclass,
                    )
                )
            updated += 1

        if not cat_df.empty:
            for _, r in cat_df.iterrows():
                ind_id = ind_map.get(r["industry"])
                cat_id = cat_map.get((ind_id, r["category"])) if ind_id else None
                if not ind_id or not cat_id:
                    continue
                comp_id = comp_map.get(config.INDUSTRY_COMPANIES[r["industry"]][0])
                session.add(
                    CategoryPerformance(
                        period_date=today,
                        industry_id=ind_id,
                        company_id=comp_id,
                        category_id=cat_id,
                        total_orders=int(r["total_orders"]),
                        revenue=float(r["revenue"]),
                        order_share_pct=float(r["order_share_pct"]),
                        aov=float(r["aov"]),
                        growth_rate_pct=float(r["growth_rate_pct"]),
                        repeat_rate_pct=float(r["repeat_rate_pct"]),
                        avg_rating=float(r["avg_rating"]),
                        return_cancel_rate_pct=float(r["return_cancel_rate_pct"]),
                        contribution_margin_pct=float(r["contribution_margin_pct"]),
                        demand_index=float(r["demand_index"]),
                        data_class=str(r["data_class"]),
                    )
                )
    return updated


def run_refresh_pipeline(trigger_type: str = "scheduled") -> Dict[str, object]:
    """Execute one full 30-minute Commerce360 refresh cycle with isolated step fault tolerance."""
    init_db()
    started = datetime.now()
    run_id = f"run-{started.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
    notes: List[str] = []
    succeeded = 0
    failed = 0

    def _run_step(label: str, fn: Callable[[], object]) -> None:
        nonlocal succeeded, failed
        try:
            res = fn()
            succeeded += 1
            notes.append(f"{label}: OK ({res})")
        except Exception as exc:
            failed += 1
            notes.append(f"{label}: FAILED ({exc})")

    def _sim():
        with session_scope(readonly=False) as s:
            return run_simulation_cycle(s, orders_per_cycle=16, rides_per_cycle=6)

    def _replay():
        with session_scope(readonly=False) as s:
            return run_replay_slice(s, slice_size=6)

    def _weather():
        with session_scope(readonly=False) as s:
            return ingest_live_weather(s, cities_limit=6)

    def _holidays():
        with session_scope(readonly=False) as s:
            return sync_indian_holidays(s)

    _run_step("Simulator", _sim)
    _run_step("HistoricalReplay", _replay)
    _run_step("OpenMeteoWeather", _weather)
    _run_step("IndianHolidays", _holidays)
    _run_step("SnapshotKPIs", _recompute_daily_snapshots)

    finished = datetime.now()
    status = "SUCCESS" if failed == 0 else ("PARTIAL" if succeeded > 0 else "FAILED")
    next_run = finished + timedelta(minutes=config.REFRESH_INTERVAL_MINUTES)

    with session_scope(readonly=False) as session:
        session.add(
            RefreshHistory(
                run_id=run_id,
                trigger_type=trigger_type,
                status=status,
                sources_succeeded=succeeded,
                sources_failed=failed,
                started_at=started,
                finished_at=finished,
                next_scheduled_at=next_run,
                summary=" | ".join(notes),
            )
        )

    return {
        "run_id": run_id,
        "status": status,
        "sources_succeeded": succeeded,
        "sources_failed": failed,
        "notes": notes,
        "finished_at": finished.isoformat(),
        "next_scheduled_at": next_run.isoformat(),
    }


if __name__ == "__main__":
    out = run_refresh_pipeline(trigger_type="cli")
    print(out)
