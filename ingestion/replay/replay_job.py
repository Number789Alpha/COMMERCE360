"""
Historical Replay Job:
Feeds slices of stored/processed historical records incrementally each cycle,
tagged data_class='HISTORICAL_DATASET'.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict

from sqlalchemy.orm import Session

from backend.models.orm import DataSource, Order
from ingestion.quality import QualityCheckReport, record_ingestion_and_quality


def run_replay_slice(session: Session, slice_size: int = 6) -> Dict[str, int]:
    """Replay a small slice of historical records as fresh cycle observations."""
    started = datetime.utcnow()
    historical_sample = (
        session.query(Order)
        .filter(Order.data_class == "HISTORICAL_DATASET")
        .order_by(Order.id.asc())
        .limit(slice_size)
        .all()
    )

    inserted = 0
    now = datetime.now()
    for src in historical_sample:
        new_ref = f"RPL-{src.company_id}-{uuid.uuid4().hex[:10].upper()}"
        session.add(
            Order(
                order_ref=new_ref,
                industry_id=src.industry_id,
                company_id=src.company_id,
                location_id=src.location_id,
                category_id=src.category_id,
                subcategory_id=src.subcategory_id,
                customer_anon_id=src.customer_anon_id,
                order_timestamp=now,
                order_date=now.date(),
                gross_amount=src.gross_amount,
                discount_amount=src.discount_amount,
                net_amount=src.net_amount,
                delivery_fee=src.delivery_fee,
                platform_commission=src.platform_commission,
                payment_method=src.payment_method,
                order_status=src.order_status,
                is_cancelled=src.is_cancelled,
                is_returned=src.is_returned,
                rating=src.rating,
                delivery_minutes=src.delivery_minutes,
                is_new_customer=False,
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="replay_engine").first()
    record_ingestion_and_quality(
        session=session,
        job_name="historical_replay_slice",
        status="SUCCESS",
        records_read=len(historical_sample),
        records_inserted=inserted,
        message=f"Replayed {inserted} historical order records.",
        started_at=started,
        quality_reports=[
            QualityCheckReport(
                check_name="replay_slice_non_empty",
                passed=inserted > 0,
                metric_value=float(inserted),
                threshold_value=1.0,
                details=f"Replayed {inserted} HISTORICAL_DATASET records",
            )
        ],
        table_name="orders",
        data_source_id=ds.id if ds else None,
    )
    return {"replayed_orders": inserted}
