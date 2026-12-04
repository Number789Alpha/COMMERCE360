"""
Commerce360 FastAPI Application Entrypoint.
Run locally: uvicorn backend.main:app --reload --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import check_db_connection
from backend.routes.analytics import router as analytics_router
from backend.routes.webhooks import router as webhooks_router

app = FastAPI(
    title="Commerce360 API",
    description="Unified Commerce Intelligence Platform: Webhooks, Analytics, Forecasting, A/B Testing & AI Analyst.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhooks_router)
app.include_router(analytics_router)


@app.get("/health")
def health_check():
    return {"status": "ok", "db_connected": check_db_connection(readonly=True)}
