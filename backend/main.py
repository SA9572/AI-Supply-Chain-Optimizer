# backend/main.py
"""
FastAPI entrypoint with endpoint stubs.
Implements:
 - /api/forecast
 - /api/route
 - /api/track
 - /api/chat

Right now these endpoints are stubs that:
 - validate input
 - return example JSON / delegate to agent.handle_query
When you say 'next' I'll fully wire them to the tool implementations.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Any, Dict, List
import uvicorn

from . import config
from .agent import handle_query

app = FastAPI(
    title="SupplyChainOptimizer API",
    description="Backend for SupplyChainOptimizer: forecast, route, tracking, AI assistant",
    version="0.1.0",
)

# CORS - allow all origins for development; change for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # production: set to your frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# Request / Response models
# -------------------------
class ForecastRequest(BaseModel):
    product_id: str
    region: str = None
    days: int = 30

class RouteRequest(BaseModel):
    depot: Dict[str, float]  # {"lat": .., "lon": ..}
    stops: List[Dict[str, float]]  # [{"lat": .., "lon": ..}, ...]
    vehicle_count: int = 1

class TrackRequest(BaseModel):
    shipment_id: str = None
    coordinates: List[Dict[str, Any]] = None  # optional list of {lat, lon, timestamp}

class ChatRequest(BaseModel):
    query: str

# -------------------------
# Endpoints (stubs)
# -------------------------
@app.get("/health")
def health():
    return {"status": "ok", "service": "SupplyChainOptimizer", "version": "0.1.0"}

@app.post("/api/forecast")
async def api_forecast(req: ForecastRequest):
    # stub: will call demand_forecast tool in next iteration
    return {
        "ok": True,
        "message": "Forecast endpoint is a stub. Say 'next' to implement model training & prediction.",
        "input": req.dict(),
    }

@app.post("/api/route")
async def api_route(req: RouteRequest):
    # stub: will call route_optimizer_ors tool in next iteration
    return {
        "ok": True,
        "message": "Route endpoint is a stub. Say 'next' to implement ORS matrix + VRP solver.",
        "input": req.dict(),
    }

@app.post("/api/track")
async def api_track(req: TrackRequest):
    # stub: will call logistics_tracker_weather tool in next iteration
    return {
        "ok": True,
        "message": "Track endpoint is a stub. Say 'next' to implement weather lookups and delay probability.",
        "input": req.dict(),
    }

@app.post("/api/chat")
async def api_chat(req: ChatRequest):
    # Use lightweight agent stub to detect intent (no OpenAI call yet).
    result = handle_query(req.query)
    return {
        "ok": True,
        "result": result,
        "message": "AI assistant is using a stubbed intent detector. Say 'next' to enable OpenAI."
    }

# If executed directly, run uvicorn (handy for local dev)
if __name__ == "__main__":
    uvicorn.run("backend.main:app", host=config.BACKEND_HOST, port=config.BACKEND_PORT, reload=True)
