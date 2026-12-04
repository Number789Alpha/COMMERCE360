"""
FastAPI Webhook & Live Ingestion Routes (Section 7 & 19):
- POST /api/v1/webhooks/orders
- POST /api/v1/webhooks/rides
- GET  /api/v1/tracking/live-events
- GET  /api/v1/system/refresh-status
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

import config
from backend.database import get_engine, session_scope
from backend.models.orm import Category, Company, Industry, Location, OrderStatusEvent, RideStatusEvent
from backend.schemas.api import OrderWebhookEvent, RideWebhookEvent

router = APIRouter(prefix="/api/v1", tags=["ingestion-webhooks"])


@router.post("/webhooks/orders")
def ingest_order_webhook(payload: OrderWebhookEvent) -> Dict[str, object]:
    """Receive an order status event (demo simulator or authorized merchant webhook)."""
    valid_statuses = config.STATUS_FLOWS.get(payload.industry)
    if not valid_statuses:
        raise HTTPException(status_code=400, detail=f"Unsupported industry: {payload.industry}")
    if payload.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status '{payload.status}' for {payload.industry}")

    with session_scope(readonly=False) as session:
        ind = session.query(Industry).filter_by(name=payload.industry).first()
        comp = session.query(Company).filter_by(name=payload.company).first()
        if not ind or not comp:
            raise HTTPException(status_code=404, detail="Industry or company not found")

        ev_ts = payload.event_timestamp or datetime.now()
        session.add(
            OrderStatusEvent(
                order_ref=payload.order_ref,
                industry_id=ind.id,
                company_id=comp.id,
                status=payload.status,
                event_timestamp=ev_ts,
                notes=payload.notes,
                data_class=payload.data_class,
            )
        )
    return {"status": "accepted", "order_ref": payload.order_ref, "event_status": payload.status, "data_class": payload.data_class}


@router.post("/webhooks/rides")
def ingest_ride_webhook(payload: RideWebhookEvent) -> Dict[str, object]:
    """Receive a mobility ride status event."""
    if payload.status not in config.STATUS_FLOWS["Mobility"]:
        raise HTTPException(status_code=400, detail=f"Invalid mobility status: {payload.status}")

    with session_scope(readonly=False) as session:
        comp = session.query(Company).filter_by(name=payload.company).first()
        if not comp:
            raise HTTPException(status_code=404, detail="Company not found")
        ev_ts = payload.event_timestamp or datetime.now()
        session.add(
            RideStatusEvent(
                ride_ref=payload.ride_ref,
                company_id=comp.id,
                status=payload.status,
                event_timestamp=ev_ts,
                notes=payload.notes,
                data_class=payload.data_class,
            )
        )
    return {"status": "accepted", "ride_ref": payload.ride_ref, "event_status": payload.status, "data_class": payload.data_class}


@router.get("/tracking/live-events")
def get_recent_tracking_events(limit: int = 30) -> Dict[str, object]:
    """Return latest order and ride status lifecycle events for the Live Tracking Center."""
    eng = get_engine(readonly=True)
    with eng.connect() as conn:
        ord_rows = conn.execute(
            text(
                "SELECT ose.order_ref AS ref, i.name AS industry, c.name AS company, "
                "ose.status, ose.event_timestamp, ose.notes, ose.data_class "
                "FROM order_status_events ose "
                "JOIN industries i ON ose.industry_id = i.id "
                "JOIN companies c ON ose.company_id = c.id "
                "ORDER BY ose.id DESC LIMIT :lim"
            ),
            {"lim": limit},
        ).mappings().all()
        ride_rows = conn.execute(
            text(
                "SELECT rse.ride_ref AS ref, 'Mobility' AS industry, c.name AS company, "
                "rse.status, rse.event_timestamp, rse.notes, rse.data_class "
                "FROM ride_status_events rse "
                "JOIN companies c ON rse.company_id = c.id "
                "ORDER BY rse.id DESC LIMIT :lim"
            ),
            {"lim": limit},
        ).mappings().all()
    return {"order_events": [dict(r) for r in ord_rows], "ride_events": [dict(r) for r in ride_rows]}


@router.get("/system/refresh-status")
def get_refresh_status() -> Dict[str, object]:
    """Return latest refresh history and data source statuses."""
    eng = get_engine(readonly=True)
    with eng.connect() as conn:
        latest = conn.execute(
            text("SELECT * FROM refresh_history ORDER BY id DESC LIMIT 1")
        ).mappings().first()
        sources = conn.execute(
            text("SELECT source_key, name, source_type, data_class, refresh_frequency, status FROM data_sources")
        ).mappings().all()
    return {
        "latest_refresh": dict(latest) if latest else None,
        "data_sources": [dict(s) for s in sources],
    }
