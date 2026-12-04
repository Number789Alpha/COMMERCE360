"""
Mobility ETL Loader (Uber Ride Analytics Dashboard).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict

import pandas as pd
from sqlalchemy.orm import Session

import config
from backend.models.orm import Category, Company, DataSource, Industry, Location, Ride
from database.taxonomy.taxonomy import resolve_category
from ingestion.quality import record_ingestion_and_quality, run_dataframe_quality_checks


def load_uber_ride_analytics(session: Session, limit: int = 1500) -> Dict[str, int]:
    """Load Uber Ride Analytics CSV from data/raw/mobility/uber_ride_analytics/ if present."""
    started = datetime.utcnow()
    folder = config.RAW_DATA_DIR / "mobility" / "uber_ride_analytics"
    csvs = list(folder.glob("*.csv")) if folder.exists() else []
    if not csvs:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csvs[0], low_memory=False).head(limit)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    veh_col = next((c for c in df.columns if "vehicle" in c), None)
    fare_col = next((c for c in df.columns if "booking_value" in c or "fare" in c), None)
    dist_col = next((c for c in df.columns if "distance" in c), None)
    stat_col = next((c for c in df.columns if "status" in c), None)
    date_col = next((c for c in df.columns if "date" in c), None)

    clean = pd.DataFrame()
    clean["vehicle"] = df[veh_col].astype(str).str.strip() if veh_col else "Go Mini"
    clean["fare"] = pd.to_numeric(df[fare_col], errors="coerce").clip(25, 10000).fillna(220.0) if fare_col else 220.0
    clean["distance"] = pd.to_numeric(df[dist_col], errors="coerce").clip(0.5, 300).fillna(8.5) if dist_col else 8.5
    clean["status"] = df[stat_col].astype(str).str.lower() if stat_col else "completed"
    clean["ride_date"] = pd.to_datetime(df[date_col], errors="coerce").dt.date.fillna(datetime.today().date()) if date_col else datetime.today().date()

    reports = run_dataframe_quality_checks(
        clean,
        table_name="rides",
        required_cols=["vehicle", "fare", "distance"],
        positive_cols=["fare", "distance"],
    )

    ind = session.query(Industry).filter_by(name="Mobility").first()
    comp = session.query(Company).filter_by(name="Uber").first()
    loc = session.query(Location).filter_by(city_name="New Delhi").first() or session.query(Location).first()
    cats = {c.name: c for c in session.query(Category).filter_by(industry_id=ind.id).all()}

    inserted = 0
    for idx, row in clean.iterrows():
        std_cat = resolve_category("Mobility", row["vehicle"], source_system="uber_analytics")
        cat_obj = cats.get(std_cat) or next(iter(cats.values()))
        is_cancel = "cancel" in row["status"]
        rdate = row["ride_date"]
        session.add(
            Ride(
                ride_ref=f"UBR-RAW-{idx}-{uuid.uuid4().hex[:6].upper()}",
                company_id=comp.id,
                location_id=loc.id,
                category_id=cat_obj.id,
                customer_anon_id=f"CUST_UBR_{idx % 500:04d}",
                ride_timestamp=datetime(rdate.year, rdate.month, rdate.day, 10, 0),
                ride_date=rdate,
                distance_km=float(row["distance"]),
                duration_minutes=round(float(row["distance"]) * 3.0, 1),
                fare_amount=float(row["fare"]),
                discount_amount=0.0,
                net_fare=float(row["fare"]),
                ride_status="cancelled" if is_cancel else "completed",
                is_cancelled=is_cancel,
                rating=None if is_cancel else 4.5,
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="uber_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_uber_ride_analytics",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=inserted,
        message=f"Loaded {inserted} Uber ride analytics records.",
        started_at=started,
        quality_reports=reports,
        table_name="rides",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": inserted}
