# backend/tools/demand_forecast.py
"""
Demand forecasting tool.

Behavior:
- Loads data from a list of candidate CSV paths (prefers /mnt/data upload if present).
- Expects columns:
    date, product_id, sales, price, promotion_flag, stock_level, region, holiday_flag, day_of_week
- Trains a RandomForestRegressor (if enough data) and returns a 30-day forecast by default.
- If training data is insufficient, returns a naive rolling-average forecast.
- Returns:
    {
      "dates": [...],
      "forecast": [...],
      "summary": "...",
      "model_used": "random_forest" or "naive"
    }
"""

import os
from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import mean_absolute_error
import joblib
from datetime import datetime, timedelta

from .. import config
from ..utils.data_loader import load_csv_with_fallback

# default forecasting horizon
DEFAULT_DAYS = 30

def _prepare_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    # Ensure required columns exist
    required = ["date", "product_id", "sales", "price", "promotion_flag", "stock_level", "region", "holiday_flag", "day_of_week"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns for forecasting: {missing}")

    # Parse date
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    # Create numeric/time features
    df["day"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year
    # Use categorical encoding for region, product_id, day_of_week
    cat_cols = ["product_id", "region", "day_of_week"]
    encoder = OneHotEncoder(sparse=False, handle_unknown="ignore")
    cat_enc = encoder.fit_transform(df[cat_cols])
    cat_names = encoder.get_feature_names_out(cat_cols)
    cat_df = pd.DataFrame(cat_enc, columns=cat_names, index=df.index)

    X = pd.concat([
        df[["price", "promotion_flag", "stock_level", "holiday_flag", "day", "month", "year"]],
        cat_df
    ], axis=1)
    y = df["sales"].astype(float)
    return X, y

def generate_forecast(product_id: str, region: str = None, days: int = DEFAULT_DAYS) -> Dict[str, Any]:
    """
    Main entrypoint for forecasting.

    Args:
        product_id: str
        region: str or None
        days: int forecast horizon

    Returns:
        dict with keys: dates, forecast, summary, model_used
    """
    # Load dataset (prefers uploaded file in /mnt/data)
    df = load_csv_with_fallback(config.DEMAND_CSV_PATHS)

    # Filter product_id & region if provided
    df = df.copy()
    df = df[df["product_id"].astype(str) == str(product_id)]
    if region:
        df = df[df["region"].astype(str) == str(region)]

    if df.empty or len(df) < 30:
        # Fallback naive forecast: last 7-day average repeated
        # If df is empty, still return zeros with message
        if df.empty:
            summary = f"No historical data found for product_id={product_id} region={region}"
            dates = [(pd.Timestamp.now() + timedelta(days=i+1)).strftime("%Y-%m-%d") for i in range(days)]
            forecast = [0.0] * days
            return {"dates": dates, "forecast": forecast, "summary": summary, "model_used": "none"}
        # else small sample -> rolling mean
        last_mean = df["sales"].tail(7).mean() if "sales" in df.columns else 0.0
        dates = [(pd.Timestamp.now() + timedelta(days=i+1)).strftime("%Y-%m-%d") for i in range(days)]
        forecast = [float(last_mean)] * days
        summary = f"Insufficient data ({len(df)} rows). Using 7-day rolling mean as forecast."
        return {"dates": dates, "forecast": forecast, "summary": summary, "model_used": "naive"}

    # Feature engineering & train-test
    try:
        X, y = _prepare_features(df)
    except Exception as e:
        return {"error": str(e)}

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.15, random_state=42)

    model = RandomForestRegressor(n_estimators=150, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, preds))

    # Forecast next `days` by using most recent date and repeating last known features,
    # updating only date features. For categorical (product/region/day_of_week) we reuse last row.
    last_row = df.sort_values("date").iloc[-1]
    base = last_row.to_dict()

    forecasts = []
    dates = []
    for i in range(1, days + 1):
        d = pd.to_datetime(base["date"]) + timedelta(days=i)
        dates.append(d.strftime("%Y-%m-%d"))
        # Build features in same order as training
        feat = {
            "price": base.get("price", 0.0),
            "promotion_flag": base.get("promotion_flag", 0),
            "stock_level": base.get("stock_level", 0),
            "holiday_flag": base.get("holiday_flag", 0),
            "day": d.day,
            "month": d.month,
            "year": d.year,
        }
        # For categorical features, build zeros + 1 for matching categories used at training.
        # Simplify: create a DataFrame with single row, then re-run encoder used in training would be required.
        # As simpler but robust approach, predict using model on a subset of numeric features if dimension mismatch occurs.
        try:
            # Construct DataFrame with same columns as X_train
            row_df = pd.DataFrame([feat])
            # append cat columns to match model input: we will create zero columns for unknown cats
            # Identify numeric columns from model input:
            model_cols = X.columns
            # create empty row with those columns
            row_full = pd.DataFrame(columns=model_cols)
            for c in model_cols:
                if c in row_df.columns:
                    row_full.at[0, c] = row_df.at[0, c]
                else:
                    # If column is missing (categorical encoded), try to infer 1 for matching product_id/region/day_of_week
                    if isinstance(c, str) and ("product_id" in c or "region" in c or "day_of_week" in c):
                        # set 1 if column name matches the last_row value
                        if str(last_row.get(c.split("_")[0])) in c:
                            row_full.at[0, c] = 1
                        else:
                            row_full.at[0, c] = 0
                    else:
                        row_full.at[0, c] = 0
            row_full = row_full.fillna(0).astype(float)
            pred = model.predict(row_full)[0]
            forecasts.append(float(max(0.0, pred)))
        except Exception:
            # As a safe fallback, use recent average
            forecasts.append(float(max(0.0, df["sales"].tail(7).mean())))

    summary = f"RandomForest trained on {len(df)} rows. Test MAE={mae:.2f}"
    return {"dates": dates, "forecast": [float(round(x, 2)) for x in forecasts], "summary": summary, "model_used": "random_forest"}
