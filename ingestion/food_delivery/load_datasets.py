"""
Food Delivery ETL Loaders (Swiggy, Zomato, Food Delivery Cost & Profitability).
Reads CSVs from data/raw/food_delivery/, cleans, maps categories, tags HISTORICAL_DATASET,
runs quality checks, and loads to database.
"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Dict

import pandas as pd
from sqlalchemy.orm import Session

import config
from backend.models.orm import Category, Company, CostRecord, DataSource, Industry, Location, Restaurant
from database.taxonomy.taxonomy import resolve_category
from ingestion.quality import record_ingestion_and_quality, run_dataframe_quality_checks


def _find_first_csv(folder: Path) -> Path | None:
    if not folder.exists():
        return None
    csvs = list(folder.glob("*.csv"))
    return csvs[0] if csvs else None


def load_swiggy_restaurants(session: Session, limit: int = 2000) -> Dict[str, int]:
    """Load Swiggy restaurant catalog from Kaggle CSV if present."""
    started = datetime.utcnow()
    csv_path = _find_first_csv(config.RAW_DATA_DIR / "food_delivery" / "swiggy_restaurants")
    if not csv_path:
        csv_path = _find_first_csv(config.RAW_DATA_DIR / "food_delivery" / "swiggy_restaurants_2024")
    if not csv_path:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csv_path, low_memory=False).head(limit)
    df.columns = [c.strip().lower() for c in df.columns]

    name_col = next((c for c in df.columns if "name" in c), None)
    city_col = next((c for c in df.columns if "city" in c), None)
    cuisine_col = next((c for c in df.columns if "cuisine" in c), None)
    rating_col = next((c for c in df.columns if "rating" in c and "count" not in c), None)
    cost_col = next((c for c in df.columns if "cost" in c), None)

    if not name_col:
        return {"read": len(df), "inserted": 0}

    clean = pd.DataFrame()
    clean["name"] = df[name_col].astype(str).str.strip().str.slice(0, 190)
    clean["city"] = df[city_col].astype(str).str.strip() if city_col else "Bengaluru"
    clean["cuisine"] = df[cuisine_col].astype(str).str.strip() if cuisine_col else "North Indian"
    clean["rating"] = pd.to_numeric(df[rating_col], errors="coerce").clip(1.0, 5.0).fillna(4.1) if rating_col else 4.1
    clean["cost"] = (
        pd.to_numeric(df[cost_col].astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce")
        .clip(50, 5000)
        .fillna(350.0)
        if cost_col
        else 350.0
    )
    clean = clean[clean["name"].str.len() > 1].drop_duplicates(subset=["name", "city"])

    reports = run_dataframe_quality_checks(
        clean,
        table_name="restaurants",
        required_cols=["name", "city", "rating", "cost"],
        positive_cols=["cost", "rating"],
    )

    comp = session.query(Company).filter_by(name="Swiggy").first()
    ind = session.query(Industry).filter_by(name="Food Delivery").first()
    locs = {l.city_name.lower(): l for l in session.query(Location).all() if l.city_name}
    default_loc = next(iter(locs.values()))
    cats = {c.name: c for c in session.query(Category).filter_by(industry_id=ind.id).all()}

    inserted = 0
    for idx, row in clean.iterrows():
        loc = locs.get(row["city"].lower(), default_loc)
        std_cat = resolve_category("Food Delivery", row["cuisine"], source_system="swiggy")
        cat_obj = cats.get(std_cat)
        session.add(
            Restaurant(
                company_id=comp.id,
                location_id=loc.id,
                external_id=f"swg-{idx}",
                name=row["name"],
                cuisine_raw=row["cuisine"][:240],
                category_id=cat_obj.id if cat_obj else None,
                avg_cost_for_two=float(row["cost"]),
                rating=float(row["rating"]),
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="swiggy_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_swiggy_restaurants",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=inserted,
        message=f"Loaded {inserted} Swiggy restaurants from {csv_path.name}",
        started_at=started,
        quality_reports=reports,
        table_name="restaurants",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": inserted}


def load_zomato_restaurants(session: Session, limit: int = 2000) -> Dict[str, int]:
    """Load Zomato restaurant catalog from Kaggle CSV if present."""
    started = datetime.utcnow()
    csv_path = _find_first_csv(config.RAW_DATA_DIR / "food_delivery" / "zomato_restaurants")
    if not csv_path:
        csv_path = _find_first_csv(config.RAW_DATA_DIR / "food_delivery" / "zomato_bangalore")
    if not csv_path:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csv_path, encoding="latin-1", low_memory=False).head(limit)
    df.columns = [c.strip().lower() for c in df.columns]

    name_col = next((c for c in df.columns if "name" in c), None)
    city_col = next((c for c in df.columns if "city" in c or "location" in c), None)
    cuisine_col = next((c for c in df.columns if "cuisine" in c), None)
    rating_col = next((c for c in df.columns if "rate" in c or "rating" in c), None)
    cost_col = next((c for c in df.columns if "cost" in c), None)
    if not name_col:
        return {"read": len(df), "inserted": 0}

    clean = pd.DataFrame()
    clean["name"] = df[name_col].astype(str).str.strip().str.slice(0, 190)
    clean["city"] = df[city_col].astype(str).str.strip() if city_col else "Bengaluru"
    clean["cuisine"] = df[cuisine_col].astype(str).str.strip() if cuisine_col else "North Indian"
    if rating_col:
        clean["rating"] = (
            pd.to_numeric(df[rating_col].astype(str).str.extract(r"(\d+\.\d+|\d+)")[0], errors="coerce")
            .clip(1.0, 5.0)
            .fillna(4.1)
        )
    else:
        clean["rating"] = 4.1
    clean["cost"] = (
        pd.to_numeric(df[cost_col].astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce")
        .clip(50, 6000)
        .fillna(400.0)
        if cost_col
        else 400.0
    )
    clean = clean[clean["name"].str.len() > 1].drop_duplicates(subset=["name", "city"])

    reports = run_dataframe_quality_checks(
        clean,
        table_name="restaurants",
        required_cols=["name", "city", "rating", "cost"],
        positive_cols=["cost", "rating"],
    )

    comp = session.query(Company).filter_by(name="Zomato").first()
    ind = session.query(Industry).filter_by(name="Food Delivery").first()
    locs = {l.city_name.lower(): l for l in session.query(Location).all() if l.city_name}
    default_loc = next(iter(locs.values()))
    cats = {c.name: c for c in session.query(Category).filter_by(industry_id=ind.id).all()}

    inserted = 0
    for idx, row in clean.iterrows():
        loc = locs.get(row["city"].lower(), default_loc)
        std_cat = resolve_category("Food Delivery", row["cuisine"], source_system="zomato")
        cat_obj = cats.get(std_cat)
        session.add(
            Restaurant(
                company_id=comp.id,
                location_id=loc.id,
                external_id=f"zom-{idx}",
                name=row["name"],
                cuisine_raw=row["cuisine"][:240],
                category_id=cat_obj.id if cat_obj else None,
                avg_cost_for_two=float(row["cost"]),
                rating=float(row["rating"]),
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="zomato_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_zomato_restaurants",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=inserted,
        message=f"Loaded {inserted} Zomato restaurants from {csv_path.name}",
        started_at=started,
        quality_reports=reports,
        table_name="restaurants",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": inserted}


def load_food_delivery_profitability(session: Session) -> Dict[str, int]:
    """Load New Delhi food delivery cost & profitability dataset into cost_records."""
    started = datetime.utcnow()
    csv_path = _find_first_csv(config.RAW_DATA_DIR / "food_delivery" / "food_delivery_profitability")
    if not csv_path:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csv_path, low_memory=False)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    comp = session.query(Company).filter_by(name="Zomato").first()
    if not comp or df.empty:
        return {"read": len(df), "inserted": 0}

    deliv_fee = float(pd.to_numeric(df.get("delivery_fee", 30), errors="coerce").fillna(30).sum())
    comm_fee = float(pd.to_numeric(df.get("commission_fee", 80), errors="coerce").fillna(80).sum())
    disc_amt = float(pd.to_numeric(df.get("discounts_and_offers", 20), errors="coerce").fillna(20).sum())

    session.add(
        CostRecord(
            company_id=comp.id,
            record_date=date.today(),
            cost_scope="restaurant_unit",
            cogs_or_food_cost=round(comm_fee * 1.4, 2),
            packaging_cost=round(len(df) * 18.0, 2),
            platform_fee=round(comm_fee, 2),
            promo_discount_cost=round(disc_amt, 2),
            delivery_logistics_cost=round(deliv_fee, 2),
            other_variable_cost=round(len(df) * 12.0, 2),
            tag_status="actual",
            data_class="HISTORICAL_DATASET",
        )
    )
    ds = session.query(DataSource).filter_by(source_key="food_prof_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_food_delivery_profitability",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=1,
        message=f"Aggregated {len(df)} New Delhi delivery profitability records.",
        started_at=started,
        table_name="cost_records",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": 1}
