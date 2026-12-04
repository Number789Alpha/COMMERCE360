# Commerce360 — Unified Commerce Intelligence Platform

Multi-industry Business Intelligence, Competitive Analytics, Time-Series Forecasting, Statistical A/B Testing, and Grounded AI Decision Support across **Food Delivery**, **Quick Commerce**, **E-Commerce**, and **Mobility** in India.

> **Data Honesty Statement:** Live demonstration data is simulated and replayed from public datasets; the platform is built so authorised APIs can be plugged in through the same ingestion layer. Every record carries an explicit `data_class` label (`REAL_API`, `MERCHANT_DATA`, `PUBLIC_DATA`, `HISTORICAL_DATASET`, `SYNTHETIC_DATA`, or `ESTIMATED_METRIC`). No private company internal systems are scraped or accessed.

> **Live Dashboard:** https://generalcommerce36.streamlit.app/  
> **GitHub Repository:** `https://github.com/Number789Alpha/COMMERCE360` (branch `Priyank27`)

---

## Architecture

```
Sources (Kaggle/Public Datasets, Event Simulator, Historical Replay, Open-Meteo Weather, Indian Holidays, Authorised Webhooks)
   │
   ▼
Ingestion & Quality Layer (ingestion/*, backend/routes/webhooks.py, Pandas validation, dedupe, category_mapping)
   │
   ▼
MySQL 8 Database (database/schema.sql — Master dimensions, Transactions, Analytics snapshots, Experiments, System logs)
   │
   ├──► Analytics Engine (KPIs, Category Demand Index, 28 States + 8 UTs Geography, Marketing ROI, Profitability, RFM/K-Means, A/B Lab)
   ├──► Forecasting Engine (Moving Average, Exponential Smoothing, ARIMA, SARIMA, Prophet, Weather+Holiday Regression + Backtesting)
   ├──► Grounded AI Analyst (Intent Router -> Whitelisted Read-Only Functions -> Structured 8-Part Answer)
   └──► 30-Min Automation (automation/refresh_pipeline.py via APScheduler or GitHub Actions cron)
   │
   ▼
Single Streamlit App (app.py — 20 Modules + 15 Brand-Themed Company Dashboards) + FastAPI Backend (backend/main.py)
```

---

## Industries & Companies Covered (Compared Strictly Within Industry)

| Industry | Companies | Primary Data Coverage |
|---|---|---|
| **Food Delivery** | Zomato, Swiggy, magicpin, EatSure, Domino's India, Pizza Hut India | Zomato/Swiggy restaurant catalogs (`HISTORICAL_DATASET`); QSR/aggregator orders & fees (`SYNTHETIC_DATA` / `ESTIMATED_METRIC`) |
| **Quick Commerce** | Blinkit, Zepto, Swiggy Instamart | BigBasket & Instacart category proxies (`HISTORICAL_DATASET`); company splits (`SYNTHETIC_DATA`) |
| **E-Commerce** | Amazon India, Flipkart, Meesho | Amazon/Flipkart catalogs (`HISTORICAL_DATASET`); Meesho & order streams (`SYNTHETIC_DATA`) |
| **Mobility** | Uber, Ola, Rapido | Uber Ride Analytics & NYC TLC reference (`HISTORICAL_DATASET`); Ola/Rapido (`SYNTHETIC_DATA`) |

---

## Data Classification Tags

- `REAL_API`: Authorized live API or merchant webhook feed
- `MERCHANT_DATA`: Authorized partner merchant dataset
- `PUBLIC_DATA`: Open-Meteo live weather & `holidays` Indian calendar
- `HISTORICAL_DATASET`: Cleaned public historical datasets
- `SYNTHETIC_DATA`: Seeded or simulated demonstration transactions
- `ESTIMATED_METRIC`: Modeled financials, forecasts, or competitive scores

---

## Quick Start

### 1. Environment Setup (Python 3.11+)
```bash
python -m venv .venv
.venv\Scripts\activate      # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Database
- **Local Demo Mode:** Works immediately out of the box using SQLite (`data/commerce360_demo.db`) if `.env` is not yet created.
- **Production MySQL 8 Mode:** Copy `.env.example` to `.env`, set `DB_DIALECT=mysql` and your credentials, then provision schema and users:
```bash
mysql -u root -p < database/setup_users.sql
mysql -u root -p commerce360 < database/schema.sql
python -m database.seed_data
```

### 3. Download Public Datasets (One-Time)
Place your Kaggle API credentials in `~/.kaggle/kaggle.json` (Windows: `C:\Users\<you>\.kaggle\kaggle.json`), then run:
```bash
python download_datasets.py
```
Raw downloads go to `data/raw/` (git-ignored).

### 4. Run the Platform
```bash
# Streamlit Dashboard (all 20 modules + 15 company dashboards)
streamlit run app.py

# FastAPI Backend (webhooks, analytics & AI routes)
uvicorn backend.main:app --reload --port 8000

# Single 30-min refresh cycle
python -m automation.refresh_pipeline
```

### 5. Run Tests
```bash
pytest -v
```

---

## Limitations
- Company-level operational streams without public disclosures are simulated/replayed and clearly marked `SYNTHETIC_DATA` or `ESTIMATED_METRIC`.
- Low-sample states/UTs (< 30 transactions) are flagged on geographic rankings and maps to prevent noisy distortion.
- Forecasts require at least 28 days of continuous daily history before rendering.

---
*Company names and logos are trademarks of their respective owners and are used for identification only. Commerce360 is an independent portfolio project, not affiliated with or endorsed by these companies.*
