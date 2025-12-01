# backend/tools/logistics_tracker_weather.py
"""
Logistics tracker that enriches GPS timeline with weather data and computes delay probability.

Behavior:
- Loads tracking/logistics data (shipment timeline with lat/lon/timestamp).
- For each point (or subset), calls weather API (placeholder) to get temperature, condition, wind.
- Computes a simplistic delay probability score based on weather severity + average speed vs expected.
- Returns:
    {
      "timeline": [
         {"timestamp": "...", "lat":..., "lon":..., "temp_c":..., "condition":"...", "wind_kph":...}
      ],
      "delay_probability": 0.23,
      "recommendations": [...]
    }

Notes:
- WEATHER API usage: expects config.WEATHER_API_KEY and a HTTP API that returns a JSON.
- This code gracefully degrades to mock weather if no API key is present.
"""

import time
from typing import List, Dict, Any
import requests
import math
import statistics
from datetime import datetime

from .. import config
from ..utils.data_loader import load_csv_with_fallback
from ..utils.geo_utils import haversine_meters

# Example weather provider URL pattern (replace with your provider)
# We'll treat config.WEATHER_API_KEY placeholder as missing and skip network calls.
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"  # public no-key hourly sample (used as example)

def _fetch_weather(lat: float, lon: float) -> Dict[str, Any]:
    """
    Fetch weather for point. Uses a public/no-key API (open-meteo) for demonstration.
    If user sets a proprietary WEATHER_API_KEY, you should modify implementation to use that provider.
    """
    # If user provided a non-placeholder key for a paid provider, they can replace logic here.
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,winddirection_10m,windspeed_10m",
            "current_weather": True,
            "timezone": "UTC"
        }
        resp = requests.get(WEATHER_API_URL, params=params, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        # extract current weather if present
        cw = data.get("current_weather", {})
        return {
            "temp_c": cw.get("temperature"),
            "wind_kph": cw.get("windspeed"),
            "wind_dir": cw.get("winddirection"),
            "condition": "unknown"
        }
    except Exception:
        # return mock/default
        return {"temp_c": None, "wind_kph": None, "wind_dir": None, "condition": "unknown"}

def track_shipment(shipment_id: str = None, coordinates: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main entrypoint.

    Args:
        shipment_id: optional. If provided and dataset exists, will load tracking rows for that ID.
        coordinates: optional list of {"lat":..., "lon":..., "timestamp":...}. If provided, uses these.

    Returns:
        dict with timeline, delay_probability, and recommendations
    """
    timeline = []

    # If coordinates provided by caller, use those directly
    if coordinates and len(coordinates) > 0:
        points = coordinates
    else:
        # Try to load from CSVs. The CSV is expected to have columns: shipment_id, timestamp, lat, lon, speed_kph (optional)
        df = load_csv_with_fallback(config.LOGISTICS_CSV_PATHS)
        if shipment_id:
            if "shipment_id" in df.columns:
                df = df[df["shipment_id"].astype(str) == str(shipment_id)]
            else:
                # allow if dataset is generic
                pass
        if df is None or df.empty:
            return {"timeline": [], "delay_probability": 0.0, "recommendations": ["No tracking data available."]}

        # Build points list from df
        pts = []
        for _, row in df.sort_values("timestamp").iterrows():
            pts.append({
                "lat": float(row.get("lat")),
                "lon": float(row.get("lon")),
                "timestamp": str(row.get("timestamp")),
                "speed_kph": float(row.get("speed_kph")) if "speed_kph" in row and not pd.isna(row.get("speed_kph")) else None
            })
        points = pts

    # For each point query weather
    # To keep API calls limited, sample every nth point if too many
    sample_every = max(1, int(len(points) / 50))  # cap ~50 weather calls
    enriched = []
    for i, p in enumerate(points):
        if i % sample_every != 0:
            # we still include the point but without an API call (set weather None)
            enriched.append({**p, **{"temp_c": None, "wind_kph": None, "condition": None}})
            continue
        w = _fetch_weather(p["lat"], p["lon"])
        enriched.append({**p, **w})

    # Compute simplistic delay probability:
    # Heuristic: if average wind > 30 kph or temp extreme (< -5 or > 40) or many points missing speed -> increase probability.
    wind_vals = [pt.get("wind_kph") for pt in enriched if pt.get("wind_kph") is not None]
    temps = [pt.get("temp_c") for pt in enriched if pt.get("temp_c") is not None]
    speed_vals = [pt.get("speed_kph") for pt in points if pt.get("speed_kph") is not None]

    prob = 0.05  # base 5%
    if wind_vals:
        avg_wind = statistics.mean(wind_vals)
        if avg_wind > 30:
            prob += 0.25
        elif avg_wind > 18:
            prob += 0.1
    if temps:
        avg_temp = statistics.mean(temps)
        if avg_temp < -5 or avg_temp > 40:
            prob += 0.15
    # if speeds are low compared to typical (assume 50 kph)
    if speed_vals:
        avg_speed = statistics.mean(speed_vals)
        if avg_speed < 20:
            prob += 0.15
        elif avg_speed < 35:
            prob += 0.06
    # missing data penalty
    missing_speed_ratio = 1 - (len(speed_vals) / max(1, len(points)))
    prob += missing_speed_ratio * 0.05

    prob = min(0.99, round(prob, 3))

    recommendations = []
    if prob > 0.4:
        recommendations.append("High chance of delay — consider rerouting or rescheduling.")
    elif prob > 0.15:
        recommendations.append("Moderate chance of delay — monitor weather and traffic.")
    else:
        recommendations.append("Low chance of delay — proceed as planned.")

    return {"timeline": enriched, "delay_probability": prob, "recommendations": recommendations}
