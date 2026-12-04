"""
Report & Data Reliability Export Generator (Module 20).
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

import pandas as pd
from sqlalchemy import text

from analytics.category_analysis import get_category_intelligence
from analytics.kpi_engine import compute_kpi_summary
from backend.database import get_engine, session_scope
from backend.models.orm import ReportHistory


def get_reliability_tables() -> Dict[str, pd.DataFrame]:
    """Fetch refresh history, ingestion logs, data quality results, and data source monitor."""
    eng = get_engine(readonly=True)
    with eng.connect() as conn:
        sources = pd.read_sql(
            text("SELECT source_key, name, source_type, data_class, refresh_frequency, status FROM data_sources"),
            conn,
        )
        refreshes = pd.read_sql(
            text("SELECT run_id, trigger_type, status, sources_succeeded, sources_failed, started_at, finished_at, next_scheduled_at, summary FROM refresh_history ORDER BY id DESC LIMIT 20"),
            conn,
        )
        ing_logs = pd.read_sql(
            text("SELECT job_name, status, records_read, records_inserted, records_rejected, message, finished_at FROM ingestion_logs ORDER BY id DESC LIMIT 25"),
            conn,
        )
        dq = pd.read_sql(
            text("SELECT table_name, check_name, passed, metric_value, threshold_value, details, checked_at FROM data_quality_results ORDER BY id DESC LIMIT 30"),
            conn,
        )
    return {
        "sources": sources,
        "refreshes": refreshes,
        "ingestion_logs": ing_logs,
        "data_quality": dq,
    }


def build_executive_markdown_report(period: str = "30d") -> str:
    """Build a downloadable Markdown executive & reliability summary report."""
    kpi = compute_kpi_summary(period=period)
    cats = get_category_intelligence(period=period)
    rel = get_reliability_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M IST")

    lines = [
        f"# Commerce360 Executive & Reliability Report ({period})",
        f"Generated: {now_str}",
        "",
        "## Platform KPIs",
        f"- Total Transactions: {kpi['total_orders']:,}",
        f"- Net Revenue: Rs {kpi['revenue']:,.2f}",
        f"- Average Order Value: Rs {kpi['aov']:,.2f}",
        f"- Period Growth: {kpi['growth_pct']:+.2f}%",
        f"- Average Rating: {kpi['avg_rating']:.2f}",
        f"- Cancellation/Return Rate: {kpi['cancel_return_pct']:.2f}%",
        f"- Data Classes Present: {', '.join(kpi['data_classes'])}",
        "",
        "## Top Categories by Category Demand Index (0-100)",
    ]
    if not cats.empty:
        for _, r in cats.head(10).iterrows():
            lines.append(
                f"- **{r['category']}** ({r['industry']}): CDI {r['demand_index']}/100 | "
                f"Orders {int(r['total_orders'])} | Share {r['order_share_pct']}% | [{r['data_class']}]"
            )

    lines.extend(["", "## Data Quality & Refresh Summary"])
    if not rel["refreshes"].empty:
        latest = rel["refreshes"].iloc[0]
        lines.append(
            f"- Latest Refresh `{latest['run_id']}`: **{latest['status']}** "
            f"({latest['sources_succeeded']} succeeded, {latest['sources_failed']} failed)"
        )
    if not rel["data_quality"].empty:
        passed_cnt = int(rel["data_quality"]["passed"].astype(bool).sum())
        total_cnt = len(rel["data_quality"])
        lines.append(f"- Recent Data Quality Checks Passed: {passed_cnt}/{total_cnt}")

    lines.extend(
        [
            "",
            "---",
            "Live demonstration data is simulated and replayed from public datasets; "
            "the platform is built so authorised APIs can be plugged in through the same ingestion layer.",
        ]
    )

    try:
        with session_scope(readonly=False) as s:
            s.add(
                ReportHistory(
                    report_name=f"Executive Reliability Report ({period})",
                    report_format="markdown",
                    period_label=period,
                    file_path="in-memory-export",
                )
            )
    except Exception:
        pass

    return "\n".join(lines)
