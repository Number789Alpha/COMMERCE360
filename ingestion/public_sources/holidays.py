"""
Indian Holiday Calendar ingestion using python 'holidays' package.
Records are tagged data_class='PUBLIC_DATA'.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import List

import holidays as py_holidays
from sqlalchemy.orm import Session

from backend.models.orm import DataSource, IndianHoliday
from ingestion.quality import QualityCheckReport, record_ingestion_and_quality


def sync_indian_holidays(session: Session, years: List[int] | None = None) -> int:
    """Populate Indian national/public holidays for forecasting external features."""
    started = datetime.utcnow()
    cur_year = date.today().year
    target_years = years or [cur_year - 1, cur_year, cur_year + 1]
    in_hols = py_holidays.country_holidays("IN", years=target_years)

    inserted = 0
    for hdate, hname in in_hols.items():
        if not session.query(IndianHoliday).filter_by(holiday_date=hdate).first():
            session.add(
                IndianHoliday(
                    holiday_date=hdate,
                    holiday_name=str(hname),
                    data_class="PUBLIC_DATA",
                )
            )
            inserted += 1

    ds = session.query(DataSource).filter_by(source_key="indian_holidays_pkg").first()
    record_ingestion_and_quality(
        session=session,
        job_name="indian_holidays_sync",
        status="SUCCESS",
        records_read=len(in_hols),
        records_inserted=inserted,
        message=f"Synced {len(in_hols)} holiday dates ({inserted} new).",
        started_at=started,
        quality_reports=[
            QualityCheckReport(
                check_name="holiday_calendar_populated",
                passed=len(in_hols) > 0,
                metric_value=float(len(in_hols)),
                threshold_value=5.0,
                details=f"Years covered: {target_years}",
            )
        ],
        table_name="indian_holidays",
        data_source_id=ds.id if ds else None,
    )
    return inserted
