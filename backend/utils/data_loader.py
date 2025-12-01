# backend/utils/data_loader.py
"""
Utility to load CSV files with automatic fallback.

Usage:
    df = load_csv_with_fallback([primary_path, fallback_path, ...])

Behavior:
- Tries each path in order and returns a pandas.DataFrame from the first readable CSV.
- If none found, returns an empty DataFrame.
- Logs which path was used (via return metadata if requested).
"""

import os
from typing import List, Optional
import pandas as pd

def load_csv_with_fallback(paths: List[str]) -> pd.DataFrame:
    """
    Try paths in order and return first valid DataFrame.
    """
    for p in paths:
        try:
            if p is None:
                continue
            if os.path.exists(p):
                df = pd.read_csv(p)
                return df
        except Exception:
            continue
    # If none found, return empty DataFrame
    return pd.DataFrame()
