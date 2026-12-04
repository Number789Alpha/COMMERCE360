"""
Commerce360 central configuration, constants, taxonomy weights, and data-class definitions.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get_setting(key: str, default: str = "") -> str:
    """Read setting from environment variables, falling back to Streamlit Cloud secrets if available."""
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


# Paths
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"
EXTERNAL_DATA_DIR = DATA_DIR / "external"
ASSETS_DIR = BASE_DIR / "assets"
LOGOS_DIR = ASSETS_DIR / "logos"
SQLITE_DEFAULT_PATH = DATA_DIR / "commerce360_demo.db"

# Runtime settings
TIMEZONE = _get_setting("TIMEZONE", "Asia/Kolkata")
RANDOM_SEED = int(_get_setting("RANDOM_SEED", "360"))
MIN_REGION_SAMPLE_SIZE = int(_get_setting("MIN_REGION_SAMPLE_SIZE", "30"))
REFRESH_INTERVAL_MINUTES = int(_get_setting("REFRESH_INTERVAL_MINUTES", "30"))
BACKEND_URL = _get_setting("BACKEND_URL", "http://localhost:8000")

# Database configuration (defaults to sqlite demo if .env/secrets are not configured; set DB_DIALECT=mysql for MySQL 8)
DB_DIALECT = _get_setting("DB_DIALECT", "mysql" if (BASE_DIR / ".env").exists() else "sqlite").lower()
DB_HOST = _get_setting("DB_HOST", "localhost")
DB_PORT = int(_get_setting("DB_PORT", "3306"))
DB_NAME = _get_setting("DB_NAME", "commerce360")
DB_USER = _get_setting("DB_USER", "commerce360_app")
DB_PASSWORD = _get_setting("DB_PASSWORD", "")
DB_READONLY_USER = _get_setting("DB_READONLY_USER", "commerce360_ro")
DB_READONLY_PASSWORD = _get_setting("DB_READONLY_PASSWORD", "")

LLM_API_KEY = _get_setting("LLM_API_KEY", "")
LLM_MODEL = _get_setting("LLM_MODEL", "gemini-2.5-flash")


def get_database_url(readonly: bool = False) -> str:
    """Build SQLAlchemy database URL from environment or Streamlit secrets."""
    ro_override = _get_setting("READONLY_DATABASE_URL", "")
    rw_override = _get_setting("DATABASE_URL", "")
    if readonly and ro_override:
        return ro_override
    if not readonly and rw_override:
        return rw_override

    if DB_DIALECT == "sqlite":
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{SQLITE_DEFAULT_PATH.as_posix()}"

    user = DB_READONLY_USER if readonly else DB_USER
    password = DB_READONLY_PASSWORD if readonly else DB_PASSWORD
    return f"mysql+pymysql://{user}:{password}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"


# Data classification honesty tags (Section 17 & 33)
DATA_CLASSES: Dict[str, Dict[str, str]] = {
    "REAL_API": {
        "label": "REAL_API",
        "color": "#22C55E",
        "description": "Authorized live API or merchant webhook feed",
    },
    "MERCHANT_DATA": {
        "label": "MERCHANT_DATA",
        "color": "#14B8A6",
        "description": "Authorized partner merchant dataset",
    },
    "PUBLIC_DATA": {
        "label": "PUBLIC_DATA",
        "color": "#3B82F6",
        "description": "Live public APIs (Open-Meteo weather, Indian holidays, public filings)",
    },
    "HISTORICAL_DATASET": {
        "label": "HISTORICAL_DATASET",
        "color": "#94A3B8",
        "description": "Cleaned public historical datasets (Kaggle / Olist / NYC TLC)",
    },
    "SYNTHETIC_DATA": {
        "label": "SYNTHETIC_DATA",
        "color": "#F59E0B",
        "description": "Simulated or seeded synthetic demonstration records",
    },
    "ESTIMATED_METRIC": {
        "label": "ESTIMATED_METRIC",
        "color": "#A855F7",
        "description": "Derived or modeled metric using documented business assumptions",
    },
}

# Category Demand Index (0-100) configurable weights (Section 4)
CDI_WEIGHTS: Dict[str, float] = {
    "order_share": 0.35,
    "growth_rate": 0.25,
    "repeat_rate": 0.20,
    "rating": 0.10,
    "margin": 0.10,
}

# Industries and companies (Section 3 - compared only within their own industry)
INDUSTRY_COMPANIES: Dict[str, List[str]] = {
    "Food Delivery": [
        "Zomato",
        "Swiggy",
        "magicpin",
        "EatSure",
        "Domino's India",
        "Pizza Hut India",
    ],
    "Quick Commerce": [
        "Blinkit",
        "Zepto",
        "Swiggy Instamart",
    ],
    "E-Commerce": [
        "Amazon India",
        "Flipkart",
        "Meesho",
    ],
    "Mobility": [
        "Uber",
        "Ola",
        "Rapido",
    ],
}

# Primary dataset coverage classification per company (Section 18)
COMPANY_DATA_COVERAGE: Dict[str, Dict[str, str]] = {
    "Zomato": {
        "primary_data_class": "HISTORICAL_DATASET",
        "coverage_note": "Restaurant catalog from Zomato datasets (HISTORICAL_DATASET); order/fee streams are ESTIMATED_METRIC / SYNTHETIC_DATA.",
    },
    "Swiggy": {
        "primary_data_class": "HISTORICAL_DATASET",
        "coverage_note": "Restaurant catalog from Swiggy datasets (HISTORICAL_DATASET); live order flows are SYNTHETIC_DATA.",
    },
    "magicpin": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "No public transaction dataset; modeled via SYNTHETIC_DATA and ESTIMATED_METRIC.",
    },
    "EatSure": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "No public transaction dataset; modeled via SYNTHETIC_DATA and ESTIMATED_METRIC.",
    },
    "Domino's India": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "Public QSR benchmarks with simulated store-level orders (SYNTHETIC_DATA / ESTIMATED_METRIC).",
    },
    "Pizza Hut India": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "Public QSR benchmarks with simulated store-level orders (SYNTHETIC_DATA / ESTIMATED_METRIC).",
    },
    "Blinkit": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "Category taxonomy grounded in BigBasket/Instacart proxies (HISTORICAL_DATASET); company split is SYNTHETIC_DATA.",
    },
    "Zepto": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "Category taxonomy grounded in BigBasket/Instacart proxies (HISTORICAL_DATASET); company split is SYNTHETIC_DATA.",
    },
    "Swiggy Instamart": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "Category taxonomy grounded in BigBasket/Instacart proxies (HISTORICAL_DATASET); company split is SYNTHETIC_DATA.",
    },
    "Amazon India": {
        "primary_data_class": "HISTORICAL_DATASET",
        "coverage_note": "Product & pricing signals from Amazon India sales dataset (HISTORICAL_DATASET); order stream replayed/synthetic.",
    },
    "Flipkart": {
        "primary_data_class": "HISTORICAL_DATASET",
        "coverage_note": "Catalog signals from Flipkart Products dataset (HISTORICAL_DATASET); order stream replayed/synthetic.",
    },
    "Meesho": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "No public transaction dataset; modeled via SYNTHETIC_DATA and Olist funnel reference.",
    },
    "Uber": {
        "primary_data_class": "HISTORICAL_DATASET",
        "coverage_note": "Ride behavior grounded in Uber Ride Analytics & NYC TLC reference history (HISTORICAL_DATASET).",
    },
    "Ola": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "No public transaction dataset; modeled via SYNTHETIC_DATA and ESTIMATED_METRIC.",
    },
    "Rapido": {
        "primary_data_class": "SYNTHETIC_DATA",
        "coverage_note": "No public transaction dataset; modeled via SYNTHETIC_DATA and ESTIMATED_METRIC.",
    },
}

# Status event lifecycles per industry (Section 7)
STATUS_FLOWS: Dict[str, List[str]] = {
    "Food Delivery": [
        "received",
        "accepted",
        "preparing",
        "ready",
        "picked up",
        "out for delivery",
        "delivered",
        "cancelled",
    ],
    "Quick Commerce": [
        "received",
        "picking",
        "packing",
        "dispatched",
        "out",
        "delivered",
    ],
    "E-Commerce": [
        "placed",
        "confirmed",
        "packed",
        "shipped",
        "out",
        "delivered",
        "returned",
    ],
    "Mobility": [
        "requested",
        "driver assigned",
        "arriving",
        "started",
        "completed",
        "cancelled",
    ],
}

# Major Indian cities with coordinates for Open-Meteo weather & geographic intelligence
INDIAN_CITIES: List[Dict[str, object]] = [
    {"city": "Bengaluru", "state": "Karnataka", "state_code": "KA", "lat": 12.9716, "lon": 77.5946, "tier": "Tier 1"},
    {"city": "Mumbai", "state": "Maharashtra", "state_code": "MH", "lat": 19.0760, "lon": 72.8777, "tier": "Tier 1"},
    {"city": "New Delhi", "state": "Delhi", "state_code": "DL", "lat": 28.6139, "lon": 77.2090, "tier": "Tier 1"},
    {"city": "Hyderabad", "state": "Telangana", "state_code": "TG", "lat": 17.3850, "lon": 78.4867, "tier": "Tier 1"},
    {"city": "Chennai", "state": "Tamil Nadu", "state_code": "TN", "lat": 13.0827, "lon": 80.2707, "tier": "Tier 1"},
    {"city": "Kolkata", "state": "West Bengal", "state_code": "WB", "lat": 22.5726, "lon": 88.3639, "tier": "Tier 1"},
    {"city": "Pune", "state": "Maharashtra", "state_code": "MH", "lat": 18.5204, "lon": 73.8567, "tier": "Tier 1"},
    {"city": "Ahmedabad", "state": "Gujarat", "state_code": "GJ", "lat": 23.0225, "lon": 72.5714, "tier": "Tier 1"},
    {"city": "Jaipur", "state": "Rajasthan", "state_code": "RJ", "lat": 26.9124, "lon": 75.7873, "tier": "Tier 2"},
    {"city": "Lucknow", "state": "Uttar Pradesh", "state_code": "UP", "lat": 26.8467, "lon": 80.9462, "tier": "Tier 2"},
    {"city": "Kochi", "state": "Kerala", "state_code": "KL", "lat": 9.9312, "lon": 76.2673, "tier": "Tier 2"},
    {"city": "Chandigarh", "state": "Chandigarh", "state_code": "CH", "lat": 30.7333, "lon": 76.7794, "tier": "Tier 2"},
    {"city": "Indore", "state": "Madhya Pradesh", "state_code": "MP", "lat": 22.7196, "lon": 75.8577, "tier": "Tier 2"},
    {"city": "Patna", "state": "Bihar", "state_code": "BR", "lat": 25.5941, "lon": 85.1376, "tier": "Tier 2"},
    {"city": "Guwahati", "state": "Assam", "state_code": "AS", "lat": 26.1445, "lon": 91.7362, "tier": "Tier 2"},
    {"city": "Bhubaneswar", "state": "Odisha", "state_code": "OR", "lat": 20.2961, "lon": 85.8245, "tier": "Tier 2"},
]
