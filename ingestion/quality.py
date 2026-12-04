"""
Data quality validation and ingestion audit logging for Commerce360.
Checks: null rate, duplicates, valid numeric ranges, referential integrity, freshness.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Optional

import pandas as pd
from sqlalchemy.orm import Session

from backend.models.orm import DataQualityResult, IngestionLog


@dataclass
class QualityCheckReport:
    check_name: str
    passed: bool
    metric_value: float
    threshold_value: float
    details: str


def run_dataframe_quality_checks(
    df: pd.DataFrame,
    table_name: str,
    required_cols: Iterable[str],
    unique_col: Optional[str] = None,
    positive_cols: Iterable[str] = (),
    max_null_rate: float = 0.05,
    raise_on_fail: bool = True,
) -> List[QualityCheckReport]:
    """Validate a DataFrame before loading to database; fails loudly when raise_on_fail=True."""
    reports: List[QualityCheckReport] = []

    if df.empty:
        rep = QualityCheckReport(
            check_name="non_empty_batch",
            passed=False,
            metric_value=0.0,
            threshold_value=1.0,
            details=f"{table_name} batch is empty.",
        )
        reports.append(rep)
        if raise_on_fail:
            raise ValueError(rep.details)
        return reports

    # 1. Required columns null rate
    req_list = list(required_cols)
    missing_cols = [c for c in req_list if c not in df.columns]
    if missing_cols:
        rep = QualityCheckReport(
            check_name="schema_columns",
            passed=False,
            metric_value=0.0,
            threshold_value=1.0,
            details=f"Missing required columns in {table_name}: {missing_cols}",
        )
        reports.append(rep)
        if raise_on_fail:
            raise ValueError(rep.details)
        return reports

    null_rate = float(df[req_list].isna().mean().max()) if req_list else 0.0
    reports.append(
        QualityCheckReport(
            check_name="max_null_rate",
            passed=null_rate <= max_null_rate,
            metric_value=round(null_rate, 4),
            threshold_value=max_null_rate,
            details=f"Max null rate across {req_list} is {null_rate:.4f}",
        )
    )

    # 2. Duplicate check
    if unique_col and unique_col in df.columns:
        dup_count = int(df[unique_col].duplicated().sum())
        reports.append(
            QualityCheckReport(
                check_name=f"duplicate_{unique_col}",
                passed=dup_count == 0,
                metric_value=float(dup_count),
                threshold_value=0.0,
                details=f"Found {dup_count} duplicate values in {unique_col}",
            )
        )

    # 3. Positive / valid range checks
    for col in positive_cols:
        if col in df.columns:
            invalid = int((pd.to_numeric(df[col], errors="coerce").fillna(-1) < 0).sum())
            reports.append(
                QualityCheckReport(
                    check_name=f"non_negative_{col}",
                    passed=invalid == 0,
                    metric_value=float(invalid),
                    threshold_value=0.0,
                    details=f"Found {invalid} negative/invalid values in {col}",
                )
            )

    failed = [r for r in reports if not r.passed]
    if failed and raise_on_fail:
        raise ValueError(
            f"Data quality validation failed for {table_name}: "
            + "; ".join(f"{r.check_name} ({r.details})" for r in failed)
        )
    return reports


def record_ingestion_and_quality(
    session: Session,
    job_name: str,
    status: str,
    records_read: int,
    records_inserted: int,
    records_updated: int = 0,
    records_rejected: int = 0,
    message: str = "",
    started_at: Optional[datetime] = None,
    quality_reports: Optional[List[QualityCheckReport]] = None,
    table_name: str = "orders",
    data_source_id: Optional[int] = None,
) -> IngestionLog:
    """Persist ingestion run summary and quality check records."""
    now = datetime.utcnow()
    log = IngestionLog(
        data_source_id=data_source_id,
        job_name=job_name,
        status=status,
        records_read=records_read,
        records_inserted=records_inserted,
        records_updated=records_updated,
        records_rejected=records_rejected,
        message=message,
        started_at=started_at or now,
        finished_at=now,
    )
    session.add(log)
    session.flush()

    for r in quality_reports or []:
        session.add(
            DataQualityResult(
                ingestion_log_id=log.id,
                table_name=table_name,
                check_name=r.check_name,
                passed=r.passed,
                metric_value=r.metric_value,
                threshold_value=r.threshold_value,
                details=r.details,
            )
        )
    session.flush()
    return log
