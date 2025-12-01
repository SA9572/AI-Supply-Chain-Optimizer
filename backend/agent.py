# backend/agent.py
"""
Lightweight agent stub.

When you say 'next' I'll expand this to:
 - call OpenAI for intent detection
 - choose the correct tool module (demand_forecast, route_optimizer_ors, logistics_tracker_weather)
 - return a structured response with explanation + tool output
"""

from typing import Dict, Any

# This is intentionally minimal so main.py can import safely.
# Full implementation (OpenAI calls, tool dispatch) will be added on your command.

def detect_intent(text: str) -> str:
    """
    Very simple intent detection placeholder.
    Returns one of: "forecast", "route", "track", "chat", or "unknown".
    This will be replaced with a call to OpenAI (or a small classifier).
    """
    t = text.lower()
    if any(k in t for k in ["forecast", "predict", "sales", "demand"]):
        return "forecast"
    if any(k in t for k in ["route", "optimi", "tsp", "vrp", "distance", "eta"]):
        return "route"
    if any(k in t for k in ["track", "shipment", "shipment", "logistic", "location", "gps"]):
        return "track"
    if any(k in t for k in ["chat", "explain", "how", "what", "why"]):
        return "chat"
    return "unknown"


def handle_query(text: str) -> Dict[str, Any]:
    """
    Minimal dispatcher: returns the detected intent and an instruction to the caller.
    Full tool-calling behavior will be implemented when you ask 'next'.
    """
    intent = detect_intent(text)
    return {
        "intent": intent,
        "note": "This is a lightweight stub. Say 'next' to generate full agent tool integrations.",
        "user_query": text,
    }
