"""A/B Testing statistical tests, AI Analyst grounding, and FastAPI endpoint tests."""
from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from ai.chatbot import ask_commerce360_analyst
from analytics.ab_testing import (
    analyze_experiment,
    calculate_required_sample_size,
    list_experiments,
    two_proportion_z_test,
    welch_t_test,
)
from backend.main import app


def test_ab_statistics_and_experiment_winner():
    n_req = calculate_required_sample_size(0.15, 0.20)
    assert n_req > 100

    z = two_proportion_z_test(140, 1000, 195, 1000)
    assert z["p_value"] < 0.05

    t = welch_t_test(np.array([40, 42, 38, 41, 39]), np.array([55, 58, 54, 56, 57]))
    assert t["p_value"] < 0.01
    assert t["diff"] > 0

    exps = list_experiments()
    assert not exps.empty
    res = analyze_experiment(int(exps.iloc[0]["id"]))
    assert res["primary_metric"] == "contribution_per_customer"
    assert "winner" in res


def test_ai_analyst_whitelisted_execution():
    res = ask_commerce360_analyst("Which food delivery platform performs better in Karnataka?")
    assert "Zomato" in res["whitelisted_fn"] or "company_comparison" in res["whitelisted_fn"]
    assert res["direct_answer"]
    assert res["limitations"]
    assert res["next_question"]


def test_fastapi_endpoints():
    client = TestClient(app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["db_connected"] is True

    r_wh = client.post(
        "/api/v1/webhooks/orders",
        json={
            "order_ref": "TEST-WH-001",
            "industry": "Food Delivery",
            "company": "Zomato",
            "status": "preparing",
            "data_class": "SYNTHETIC_DATA",
        },
    )
    assert r_wh.status_code == 200
    assert r_wh.json()["status"] == "accepted"

    r_ai = client.post("/api/v1/ai/ask", json={"question": "Which e-commerce platform has the higher return rate?"})
    assert r_ai.status_code == 200
    assert "direct_answer" in r_ai.json()
