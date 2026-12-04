"""
FastAPI Analytics, Forecasting, A/B Testing & AI Analyst Routes.
"""
from __future__ import annotations

from typing import Dict, Optional

from fastapi import APIRouter

from ai.chatbot import ask_commerce360_analyst
from analytics.ab_testing import analyze_experiment, list_experiments
from analytics.category_analysis import get_category_intelligence
from analytics.kpi_engine import compute_kpi_summary, get_company_comparison_table
from backend.schemas.api import AIQuestionRequest
from forecasting.demand_forecasting import generate_demand_forecast

router = APIRouter(prefix="/api/v1", tags=["analytics-ai"])


@router.get("/analytics/kpis")
def api_kpis(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    state_name: Optional[str] = None,
    period: str = "30d",
) -> Dict[str, object]:
    res = compute_kpi_summary(industry=industry, company=company, state_name=state_name, period=period)
    res["sparkline"] = res["sparkline"].to_dict(orient="records")
    return res


@router.get("/analytics/companies")
def api_company_comparison(industry: str, period: str = "30d") -> Dict[str, object]:
    df = get_company_comparison_table(industry=industry, period=period)
    return {"industry": industry, "companies": df.to_dict(orient="records")}


@router.get("/analytics/categories")
def api_category_intelligence(industry: Optional[str] = None, period: str = "30d") -> Dict[str, object]:
    df = get_category_intelligence(industry=industry, period=period)
    return {"categories": df.to_dict(orient="records")}


@router.get("/forecasts/demand")
def api_demand_forecast(
    industry: Optional[str] = None,
    company: Optional[str] = None,
    model_name: str = "Regression (Weather + Holidays)",
    horizon_days: int = 30,
) -> Dict[str, object]:
    fc = generate_demand_forecast(
        industry=industry,
        company=company,
        model_name=model_name,
        horizon_days=horizon_days,
    )
    if fc.get("sufficient_coverage"):
        fc["history_df"] = fc["history_df"].tail(30).to_dict(orient="records")
        fc["forecast_df"] = fc["forecast_df"].to_dict(orient="records")
    return fc


@router.get("/experiments")
def api_list_experiments() -> Dict[str, object]:
    df = list_experiments()
    return {"experiments": df.to_dict(orient="records")}


@router.get("/experiments/{experiment_id}/analyze")
def api_analyze_experiment(experiment_id: int) -> Dict[str, object]:
    return analyze_experiment(experiment_id)


@router.post("/ai/ask")
def api_ai_analyst(req: AIQuestionRequest) -> Dict[str, object]:
    res = ask_commerce360_analyst(req.question)
    table = res.get("table")
    if hasattr(table, "to_dict"):
        res["table"] = table.to_dict(orient="records")
    res.pop("forecast_result", None)
    return res
