import pandas as pd
import numpy as np

# Compute before/after summary metrics around an event date
def compute_before_after_metrics(
    df_region: pd.DataFrame,
    event_date: pd.Timestamp,
    months_before: int = 12,
    months_after: int = 12
) -> dict:
    start_before = event_date - pd.DateOffset(months=months_before)
    end_after = event_date + pd.DateOffset(months=months_after)

    window = df_region[(df_region["date"] >= start_before) & (df_region["date"] <= end_after)].copy()
    window["period"] = np.where(window["date"] < event_date, "Before", "After")

    before = window[window["period"] == "Before"]["median_price"]
    after = window[window["period"] == "After"]["median_price"]

    before_avg = float(before.mean()) if len(before) else np.nan
    after_avg = float(after.mean()) if len(after) else np.nan

    pct_change = np.nan
    if np.isfinite(before_avg) and before_avg != 0 and np.isfinite(after_avg):
        pct_change = (after_avg - before_avg) / before_avg * 100.0

    return {
        "window_df": window,
        "before_avg": before_avg,
        "after_avg": after_avg,
        "pct_change": pct_change,
        "start_before": start_before,
        "end_after": end_after
    }