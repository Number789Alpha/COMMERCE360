"""
E-Commerce ETL Loader (Amazon India Sales & Flipkart Products).
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

import pandas as pd
from sqlalchemy.orm import Session

import config
from backend.models.orm import Category, Company, DataSource, Industry, Product
from database.taxonomy.taxonomy import resolve_category
from ingestion.quality import record_ingestion_and_quality, run_dataframe_quality_checks


def load_amazon_india_products(session: Session, limit: int = 1200) -> Dict[str, int]:
    """Load Amazon India sales catalog from Kaggle CSV if downloaded."""
    started = datetime.utcnow()
    folder = config.RAW_DATA_DIR / "ecommerce" / "amazon_sales_india"
    csvs = list(folder.glob("*.csv")) if folder.exists() else []
    if not csvs:
        return {"read": 0, "inserted": 0}

    df = pd.read_csv(csvs[0], low_memory=False).head(limit)
    df.columns = [c.strip().lower() for c in df.columns]
    name_col = next((c for c in df.columns if "product_name" in c or "name" in c), None)
    cat_col = next((c for c in df.columns if "category" in c), None)
    sp_col = next((c for c in df.columns if "discounted_price" in c), None)
    mrp_col = next((c for c in df.columns if "actual_price" in c), None)
    rating_col = next((c for c in df.columns if "rating" == c), None)
    if not name_col:
        return {"read": len(df), "inserted": 0}

    def _num(series, default=499.0):
        return pd.to_numeric(series.astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce").fillna(default)

    clean = pd.DataFrame()
    clean["name"] = df[name_col].astype(str).str.strip().str.slice(0, 240)
    clean["raw_cat"] = df[cat_col].astype(str).str.split("|").str[0].str.strip() if cat_col else "Electronics"
    clean["sp"] = _num(df[sp_col], 499.0).clip(10, 250000) if sp_col else 499.0
    clean["mrp"] = _num(df[mrp_col], 699.0).clip(10, 250000) if mrp_col else clean["sp"]
    clean["rating"] = pd.to_numeric(df[rating_col], errors="coerce").clip(1.0, 5.0).fillna(4.2) if rating_col else 4.2
    clean = clean[clean["name"].str.len() > 1]

    reports = run_dataframe_quality_checks(
        clean,
        table_name="products",
        required_cols=["name", "raw_cat", "sp", "mrp"],
        positive_cols=["sp", "mrp"],
    )

    ind = session.query(Industry).filter_by(name="E-Commerce").first()
    comp = session.query(Company).filter_by(name="Amazon India").first()
    cats = {c.name: c for c in session.query(Category).filter_by(industry_id=ind.id).all()}

    inserted = 0
    for idx, row in clean.iterrows():
        std_cat = resolve_category("E-Commerce", row["raw_cat"], source_system="amazon_india")
        cat_obj = cats.get(std_cat) or next(iter(cats.values()))
        disc = max(0.0, round(((row["mrp"] - row["sp"]) / max(1.0, row["mrp"])) * 100.0, 2))
        session.add(
            Product(
                company_id=comp.id,
                category_id=cat_obj.id,
                external_id=f"amz-{idx}",
                name=row["name"],
                source_category_label=row["raw_cat"][:150],
                mrp=float(row["mrp"]),
                selling_price=float(row["sp"]),
                discount_pct=disc,
                rating=float(row["rating"]),
                data_class="HISTORICAL_DATASET",
            )
        )
        inserted += 1

    ds = session.query(DataSource).filter_by(source_key="amazon_india_kaggle").first()
    record_ingestion_and_quality(
        session=session,
        job_name="etl_amazon_india_products",
        status="SUCCESS",
        records_read=len(df),
        records_inserted=inserted,
        message=f"Loaded {inserted} Amazon India catalog records.",
        started_at=started,
        quality_reports=reports,
        table_name="products",
        data_source_id=ds.id if ds else None,
    )
    return {"read": len(df), "inserted": inserted}
