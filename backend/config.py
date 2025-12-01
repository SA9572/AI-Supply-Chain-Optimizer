# backend/config.py
"""
Configuration loader for API keys and app settings.
Reads from environment variables and provides defaults.
"""

import os
from dotenv import load_dotenv

# Attempt to load a .env file in project root (if present)
load_dotenv()

ORS_API_KEY = os.getenv("ORS_API_KEY", "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjM0ZjU4ZDlmNmRjZTRjM2U5YzVkN2UxMmJmNzIwOGMyIiwiaCI6Im11cm11cjY0In0=")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "0d7f7658ac9b6890a08d47ac5ce63e97")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "AIzaSyArzwdEfBygl7rlDH6VUuRzw8SzErV-R0M")

# Useful constants
BACKEND_HOST = os.getenv("BACKEND_HOST", "0.0.0.0")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", 8000))

# Paths for fallback/demo usage
# Note: The user uploaded files are available (if present) under /mnt/data/
DEMAND_CSV_PATHS = [
    "/mnt/data/demand_forecasting_sample.csv",
    os.path.join(os.path.dirname(__file__), "demo_data", "demand_data.csv"),
]

LOGISTICS_CSV_PATHS = [
    "/mnt/data/logistics_tracking_dataset.csv",
    os.path.join(os.path.dirname(__file__), "demo_data", "logistics_data.csv"),
]

ROUTE_CSV_PATHS = [
    "/mnt/data/route_optimization_dataset.csv",
    os.path.join(os.path.dirname(__file__), "demo_data", "route_data.csv"),
]
