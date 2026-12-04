"""
AI Commerce360 Analyst - Structured Response Builder.
Produces grounded answers containing all 8 required components (Section 15),
optionally enhanced by Gemini API when LLM_API_KEY is configured.
"""
from __future__ import annotations

import json
from typing import Dict, Optional

import pandas as pd
import requests

import config


def _optional_llm_narrative(question: str, fact_summary: str) -> Optional[str]:
    """Optionally polish explanation using Gemini API if LLM_API_KEY is set."""
    if not config.LLM_API_KEY:
        return None
    try:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{config.LLM_MODEL}:generateContent?key={config.LLM_API_KEY}"
        )
        prompt = (
            "You are the Commerce360 AI Analyst. Summarize ONLY the verified figures below in 2-3 crisp sentences. "
            "Do not invent any numbers or claims outside the verified data.\n\n"
            f"Question: {question}\nVerified Data:\n{fact_summary}"
        )
        resp = requests.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=10,
        )
        if resp.ok:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None
    return None


def build_analyst_response(
    question: str,
    intent: str,
    entities: Dict[str, Optional[str]],
    result: Dict[str, object],
) -> Dict[str, object]:
    """Assemble the 8-part grounded analyst answer."""
    period = entities.get("period") or "30d"
    geo = entities.get("city_name") or entities.get("state_name") or "All India (28 States & 8 UTs)"
    industry = str(result.get("industry") or entities.get("industry") or "All Industries")
    data_classes = result.get("data_classes") or ["SYNTHETIC_DATA"]
    table: pd.DataFrame = result.get("table", pd.DataFrame())

    direct_answer = "Analysis complete based on verified Commerce360 records."
    metrics_summary: Dict[str, object] = {}
    interpretation = "Focus capital and promotions on high-demand categories with healthy contribution margins."
    next_question = "Which state offers the strongest growth opportunity for the next 30 days?"

    if intent == "compare_companies" and not table.empty:
        top = table.iloc[0]
        direct_answer = (
            f"Within {industry}, **{top['company']}** leads on revenue (Rs {top['revenue']:,.0f}, "
            f"{top['order_share_pct']}% share, avg rating {top['avg_rating']:.2f}, "
            f"cancellation {top['cancel_pct']:.1f}%)."
        )
        metrics_summary = {
            "Leader": top["company"],
            "Leader Revenue": f"Rs {top['revenue']:,.0f}",
            "Order Share": f"{top['order_share_pct']}%",
            "Avg Rating": f"{top['avg_rating']:.2f}",
        }
        interpretation = f"Companies are compared strictly within {industry}. Balance order share with cancellation control."
        next_question = f"What will {top['company']} demand look like next month?"

    elif intent == "category_demand" and not table.empty:
        top = table.iloc[0]
        direct_answer = (
            f"**{top['category']}** ({top['industry']}) ranks #1 by Category Demand Index "
            f"({top['demand_index']}/100) with {top['order_share_pct']}% share and {top['growth_rate_pct']}% growth."
        )
        metrics_summary = {
            "Top Category": top["category"],
            "Demand Index": f"{top['demand_index']}/100",
            "Order Share": f"{top['order_share_pct']}%",
            "Growth %": f"{top['growth_rate_pct']}%",
        }
        interpretation = "High Demand Index categories combine scale, repeat behavior, and healthy margins."
        next_question = f"Which state has the highest revenue for {top['category']}?"

    elif intent == "geographic_opportunity" and not table.empty:
        top = table.iloc[0]
        fastest = table.sort_values("growth_pct", ascending=False).iloc[0]
        direct_answer = (
            f"**{top['state_name']}** generates the highest volume (Rs {top['revenue']:,.0f}, {int(top['total_orders'])} txns), "
            f"while **{fastest['state_name']}** shows the fastest growth ({fastest['growth_pct']}%)."
        )
        metrics_summary = {
            "Top Revenue State": top["state_name"],
            "Top State Revenue": f"Rs {top['revenue']:,.0f}",
            "Fastest Growing": f"{fastest['state_name']} ({fastest['growth_pct']}%)",
        }
        interpretation = "Low-sample regions (<30 txns) are excluded from rankings to prevent noisy geographic bias."
        next_question = f"Which categories lead demand in {top['state_name']}?"

    elif intent == "return_cancel_analysis" and not table.empty:
        metric_col = "return_pct" if "return_pct" in table.columns and industry == "E-Commerce" else "cancel_pct"
        worst = table.sort_values(metric_col, ascending=False).iloc[0]
        direct_answer = (
            f"In {industry}, **{worst['company']}** has the highest {metric_col.replace('_', ' ')} "
            f"at **{worst[metric_col]:.1f}%**."
        )
        metrics_summary = {
            "Highest Rate Platform": worst["company"],
            "Rate %": f"{worst[metric_col]:.1f}%",
            "Avg Rating": f"{worst['avg_rating']:.2f}",
        }
        interpretation = "Elevated returns/cancellations directly erode net contribution margin and repeat retention."
        next_question = f"What is the profitability impact of returns in {industry}?"

    elif intent == "forecast_demand":
        fc = result.get("forecast_result", {})
        if fc.get("sufficient_coverage"):
            fc_df = fc["forecast_df"]
            total_fc = float(fc_df["forecast"].sum())
            m = fc["metrics"]
            direct_answer = (
                f"Over the next {fc['horizon_days']} days, projected demand is **{total_fc:,.0f} orders** "
                f"using `{fc['model_name']}` (backtest MAPE: {m['mape']}%, RMSE: {m['rmse']})."
            )
            metrics_summary = {
                "30d Projected Orders": f"{total_fc:,.0f}",
                "Model": fc["model_name"],
                "Backtest MAPE": f"{m['mape']}%",
                "Backtest RMSE": f"{m['rmse']}",
            }
            interpretation = "Forecast incorporates day-of-week seasonality, Open-Meteo weather signals, and Indian holiday flags."
        else:
            direct_answer = fc.get("reason", "Insufficient historical coverage to produce a validated forecast.")
        next_question = "How do all 6 forecasting models compare on backtest RMSE?"

    elif intent == "profitability_marketing" and not table.empty:
        top = table.iloc[0]
        direct_answer = (
            f"**{top['company']}** posts an estimated contribution margin of **{top['contribution_margin_pct']}%** "
            f"with cost/order Rs {top['cost_per_order']:.0f} and Marketing ROI {top['marketing_roi']}x (tagged `{top['tag_status']}`)."
        )
        metrics_summary = {
            "Company": top["company"],
            "Contribution Margin": f"{top['contribution_margin_pct']}%",
            "Cost / Order": f"Rs {top['cost_per_order']:.0f}",
            "Marketing ROI": f"{top['marketing_roi']}x",
        }
        interpretation = "Attributed and incremental campaign revenues are tracked separately; unit economics use explicit cost tags."
        next_question = "Which A/B pricing experiment delivers the best contribution per customer?"

    elif intent == "ab_experiment":
        det = result.get("experiment_detail", {})
        if det and "winner" in det:
            tm = det["primary_metric_test"]
            direct_answer = (
                f"Experiment **{det['name']}**: winner on primary metric (`{det['primary_metric']}`) is "
                f"**{det['winner']}** (lift Rs {tm['diff']:+.2f}/customer, p={tm['p_value']})."
            )
            metrics_summary = {
                "Winner": det["winner"],
                "Lift / Customer": f"Rs {tm['diff']:+.2f}",
                "p-value": f"{tm['p_value']}",
                "Est. Monthly Impact": f"Rs {det['estimated_monthly_incremental_contribution']:,.0f}",
            }
            interpretation = "Winners are selected by contribution per customer rather than raw order count."
        next_question = "What strategic recommendations should we prioritize this quarter?"

    else:
        kpi = result.get("kpi", {})
        if kpi:
            direct_answer = (
                f"Across {industry} ({geo}, {period}), Commerce360 recorded **{kpi['total_orders']:,} transactions**, "
                f"**Rs {kpi['revenue']:,.0f}** net revenue, AOV **Rs {kpi['aov']:,.0f}**, and growth **{kpi['growth_pct']:+.1f}%**."
            )
            metrics_summary = {
                "Transactions": f"{kpi['total_orders']:,}",
                "Net Revenue": f"Rs {kpi['revenue']:,.0f}",
                "AOV": f"Rs {kpi['aov']:,.0f}",
                "Growth": f"{kpi['growth_pct']:+.1f}%",
            }

    polished = _optional_llm_narrative(question, json.dumps(metrics_summary))
    if polished:
        interpretation = polished

    return {
        "direct_answer": direct_answer,
        "metrics": metrics_summary,
        "table": table,
        "chart_type": result.get("chart_type", "table"),
        "x_col": result.get("x_col"),
        "y_col": result.get("y_col"),
        "forecast_result": result.get("forecast_result"),
        "period": period,
        "geography": geo,
        "industry": industry,
        "data_classes": data_classes,
        "whitelisted_fn": result.get("fn_name", ""),
        "limitations": (
            "Figures combine public/historical datasets with labelled synthetic & estimated metrics; "
            "no private company internal systems are connected."
        ),
        "interpretation": interpretation,
        "next_question": next_question,
    }
