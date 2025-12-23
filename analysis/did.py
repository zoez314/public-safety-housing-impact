import pandas as pd
import numpy as np

def did_summary(
    treatment: pd.DataFrame,
    control: pd.DataFrame,
    event_date: pd.Timestamp,
    months_before: int = 12,
    months_after: int = 12
) -> dict:
    # Define window
    start_before = event_date - pd.DateOffset(months=months_before)
    end_after = event_date + pd.DateOffset(months=months_after)

    t = treatment[(treatment["date"] >= start_before) & (treatment["date"] <= end_after)].copy()
    c = control[(control["date"] >= start_before) & (control["date"] <= end_after)].copy()

    # Label periods
    t["period"] = np.where(t["date"] < event_date, "Before", "After")
    c["period"] = np.where(c["date"] < event_date, "Before", "After")

    # Compute means
    t_before = float(t[t["period"] == "Before"]["median_price"].mean()) if len(t[t["period"] == "Before"]) else np.nan
    t_after  = float(t[t["period"] == "After"]["median_price"].mean()) if len(t[t["period"] == "After"]) else np.nan
    c_before = float(c[c["period"] == "Before"]["median_price"].mean()) if len(c[c["period"] == "Before"]) else np.nan
    c_after  = float(c[c["period"] == "After"]["median_price"].mean()) if len(c[c["period"] == "After"]) else np.nan

    # Deltas
    t_delta = t_after - t_before if np.isfinite(t_before) and np.isfinite(t_after) else np.nan
    c_delta = c_after - c_before if np.isfinite(c_before) and np.isfinite(c_after) else np.nan
    did = t_delta - c_delta if np.isfinite(t_delta) and np.isfinite(c_delta) else np.nan

    # DID as percentage of treatment pre-event mean (common in writeups)
    did_pct = (did / t_before * 100.0) if np.isfinite(did) and np.isfinite(t_before) and t_before != 0 else np.nan

    return {
        "window": (start_before, end_after),
        "t_before": t_before,
        "t_after": t_after,
        "c_before": c_before,
        "c_after": c_after,
        "t_delta": t_delta,
        "c_delta": c_delta,
        "did": did,
        "did_pct": did_pct,
        "t_window_df": t,
        "c_window_df": c,
    }