"""
AI Commerce360 Analyst - Intent Classification & Entity Extraction.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

import config
from database.taxonomy.taxonomy import INDIA_STATES_AND_UTS, TAXONOMY


def extract_entities(question: str) -> Dict[str, Optional[str]]:
    """Extract industry, company, category, state/city, and period from natural language."""
    q = question.lower()

    # Company
    company: Optional[str] = None
    industry: Optional[str] = None
    for ind, comps in config.INDUSTRY_COMPANIES.items():
        for cname in comps:
            if cname.lower() in q:
                company = cname
                industry = ind
                break
        if company:
            break

    # Industry keywords if not implied by company
    if not industry:
        if any(k in q for k in ("food", "restaurant", "swiggy", "zomato", "delivery platform", "thali")):
            industry = "Food Delivery"
        elif any(k in q for k in ("quick commerce", "10-min", "grocery", "blinkit", "zepto", "stockout")):
            industry = "Quick Commerce"
        elif any(k in q for k in ("e-commerce", "ecommerce", "return rate", "amazon", "flipkart", "meesho")):
            industry = "E-Commerce"
        elif any(k in q for k in ("ride", "mobility", "cab", "bike", "auto", "uber", "ola", "rapido")):
            industry = "Mobility"

    # State or City
    state_name: Optional[str] = None
    city_name: Optional[str] = None
    for st_name, _, _, _, cap_city, _, _, _ in INDIA_STATES_AND_UTS:
        if st_name.lower() in q:
            state_name = st_name
            break
        if cap_city.lower() in q:
            city_name = cap_city
            state_name = st_name
            break
    if not city_name:
        for city_meta in config.INDIAN_CITIES:
            if str(city_meta["city"]).lower() in q:
                city_name = str(city_meta["city"])
                state_name = str(city_meta["state"])
                break

    # Category
    category: Optional[str] = None
    search_inds = [industry] if industry else list(TAXONOMY.keys())
    for ind in search_inds:
        for cat in TAXONOMY.get(ind, {}):
            if cat.lower() in q:
                category = cat
                industry = industry or ind
                break
        if category:
            break

    # Period
    period = "30d"
    if "7d" in q or "week" in q or "7 day" in q:
        period = "7d"
    elif "3m" in q or "quarter" in q or "90 day" in q:
        period = "3m"
    elif "6m" in q or "half year" in q:
        period = "6m"
    elif "1y" in q or "year" in q:
        period = "1y"

    return {
        "industry": industry,
        "company": company,
        "category": category,
        "state_name": state_name,
        "city_name": city_name,
        "period": period,
    }


def classify_intent(question: str) -> str:
    """Classify user question into a whitelisted analytics intent."""
    q = question.lower()
    if any(k in q for k in ("forecast", "predict", "next month", "future", "projection")):
        return "forecast_demand"
    if any(k in q for k in ("return rate", "cancel", "cancellation")):
        return "return_cancel_analysis"
    if any(k in q for k in ("state", "city", "opportunity", "region", "geography", "where")):
        return "geographic_opportunity"
    if any(k in q for k in ("category", "categories", "stockout", "demand index", "preferred")):
        return "category_demand"
    if any(k in q for k in ("profit", "margin", "roas", "cac", "marketing", "roi", "contribution")):
        return "profitability_marketing"
    if any(k in q for k in ("a/b", "experiment", "test", "p-value", "discount")):
        return "ab_experiment"
    if any(k in q for k in ("compare", "better", "vs", "versus", "which platform", "perform")):
        return "compare_companies"
    if any(k in q for k in ("prioritise", "prioritize", "recommend", "strategy", "should")):
        return "strategic_recommendation"
    return "executive_overview"
