"""
AI Commerce360 Analyst orchestrator:
question -> intent -> entities -> whitelisted read-only analytics -> grounded response + minimal log.
"""
from __future__ import annotations

import hashlib
import json
from typing import Dict

from ai.intent_router import classify_intent, extract_entities
from ai.query_engine import run_whitelisted_query
from ai.response_builder import build_analyst_response
from backend.database import session_scope
from backend.models.orm import ChatbotQuery


def ask_commerce360_analyst(question: str) -> Dict[str, object]:
    """Answer a natural-language business question using strictly whitelisted read-only analytics."""
    q = (question or "").strip()
    if not q:
        q = "Give me an executive overview across all industries."

    intent = classify_intent(q)
    entities = extract_entities(q)
    result = run_whitelisted_query(intent, entities)
    response = build_analyst_response(q, intent, entities, result)

    # Minimal anonymized query logging (Section 23)
    try:
        q_hash = hashlib.sha256(q.encode("utf-8")).hexdigest()
        with session_scope(readonly=False) as session:
            session.add(
                ChatbotQuery(
                    question_hash=q_hash,
                    intent=intent,
                    extracted_entities_json=json.dumps(entities),
                    whitelisted_fn=str(result.get("fn_name", "")),
                    response_status="SUCCESS",
                )
            )
    except Exception:
        pass

    return response
