# Commerce360 Architecture

Commerce360 is structured as a **modular monolith**:
- **Frontend (`app.py`, `frontend/`)**: Single Streamlit application serving 20 analytics modules and 15 brand-accented company dashboards. Reads only through `analytics/`, `forecasting/`, `ai/`, and `automation/` layers (no SQL inside UI page files).
- **Backend (`backend/`)**: FastAPI application exposing webhook ingestion (`/api/v1/webhooks/orders`, `/api/v1/webhooks/rides`), analytics, forecasting, experiments, and AI endpoints.
- **Database (`database/`)**: MySQL 8.0 schema (`database/schema.sql`) with SQLAlchemy ORM (`backend/models/orm.py`), strict foreign keys, unique constraints, and a dedicated read-only user (`commerce360_ro`) for AI queries.
- **Ingestion (`ingestion/`)**: One-time Kaggle CSV ETL loaders, event simulator, historical replay job, Open-Meteo weather client, and Indian holiday calendar sync, all gated by `ingestion/quality.py`.
- **Automation (`automation/`)**: Independent 30-minute refresh pipeline runnable via APScheduler or `.github/workflows/refresh.yml`.
