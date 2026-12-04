"""
Quick Commerce ETL Loader (BigBasket 28k Products proxy).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict

import pandas as pd
from sqlalchemy.orm import Session

import config
from backend.models.orm import Category, Company, DataSource, Industry, Product
from database.taxonomy.taxonomy import resolve_category
from ingestion.quality import record_ingestion_and_quality, run_dataframe_quality_checks


def load_bigbasket_products(session: Session, limit: int = 1500) -> Dict[str, int]:
    """Load BigBasket product taxonomy proxy for Quick Commerce companies."""
    started = datetime.utcnow()
    folder = config.RAW_DATA_DIR / "quick_commerce" / "bigbasket_products"
    csvs = list(folder.glob("*.csv")) if folder.exists() else []
    if not csvs:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csvs[0], low_memory=False).head(limit)
    df.columns = [c.strip().lower() for c in df.columns]
    name_col = next((c for c in df.columns if "product" in c or "name" in c), None)
    cat_col = next((c for c in df.columns if "category" in c), None)
    sp_col = next((c for c in df.columns if "sale_price" in c or "price" in c), None)
    mrp_col = next((c for c in df.columns if "market_price" in c or "mrp" in c), None)
    if not name_col:
        return {"read": len(df), "inserted": 0}

    clean = pd.DataFrame()
    clean["name"] = df[name_col].astype(str).str.strip().str.slice(0, 240)
    clean["raw_cat"] = df[cat_col].astype(str).str.strip() if cat_col else "Grocery"
    clean["sp"] = pd.to_numeric(df[sp_col], errors="coerce").clip(5, 50000).fillna(120.0) if sp_col else 120.0
    clean["mrp"] = pd.to_numeric(df[mrp_col], errors="coerce").clip(5, 50000).fillna(clean["sp"]) if mrp_col else clean["sp"]
    clean = clean[clean["name"].str.len() > 1]

    reports = run_dataframe_quality_checks(
        clean,
        table_name="products",
        required_cols=["name", "raw_cat", "sp", "mrp"],
        positive_cols=["sp", "mrp"],
    )

    ind = session.query(Industry).filter_by(name="Quick Commerce").first()
    comp = session.query(Company).filter_by(name="Blinkit").first()
    cats = {c.name: c for c in session.query(Category).filter_by(industry_id=ind.id).all()}

    inserted = 0
    for idx, row in clean.iterrows():
        std_cat = resolve_category("Quick Commerce", row["raw_cat"], source_system="bigbasket")
        cat_obj = cats.get(std_cat) or next(iter(cats.values()))
        disc = max(0.0, round(((row["mrp"] - row["sp"]) / max(1.0, row["mrp"])) * 100.0, 2))
        session.add(
            Product(
                company_id=comp.id,
                category_id=cat_obj.id,
                external_id=f"bb-{idx}",
                name=row["name"],
                source_category_label=row["raw_cat"][:150],
                mrp=float(row["mrp"]),
                selling_price=float(row["sp"]),
                discount_pct=disc,
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="bigbasket_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_bigbasket_products",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=inserted,
        message=f"Loaded {inserted} BigBasket product proxy items.",
        started_at=started,
        quality_reports=reports,
        table_name="products",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": inserted}
