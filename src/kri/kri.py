"""
kri.py — Key Risk Indicator (KRI) computation and breach flagging

ICH E6(R3) aligned. Each KRI is evaluated at the latest snapshot week
and compared to amber/red thresholds. Returns per-site KRI status table
and a breach summary.
"""

import pandas as pd
import numpy as np
from src.data.simulate import KRI_THRESHOLDS

KRI_COLS = list(KRI_THRESHOLDS.keys())

# ae_reporting_rate: LOW is bad (under-reporting). All others: HIGH is bad.
LOW_IS_BAD = {"ae_reporting_rate"}


def compute_kri_status(kri_df: pd.DataFrame, week: int = None) -> pd.DataFrame:
    """
    Compute KRI status (OK / AMBER / RED) for each site at a given week
    (default: latest available).

    Returns one row per site with KRI values and status columns.
    """
    if week is None:
        week = kri_df["WEEK"].max()

    snapshot = kri_df[kri_df["WEEK"] == week].copy()

    for kri in KRI_COLS:
        thresh = KRI_THRESHOLDS[kri]
        amber_t = thresh["amber"]
        red_t   = thresh["red"]

        def _status(val, kri=kri, amber_t=amber_t, red_t=red_t):
            if kri in LOW_IS_BAD:
                # Low value = bad
                if val <= red_t:   return "RED"
                if val <= amber_t: return "AMBER"
                return "OK"
            else:
                if val >= red_t:   return "RED"
                if val >= amber_t: return "AMBER"
                return "OK"

        snapshot[f"{kri}_STATUS"] = snapshot[kri].apply(_status)

    return snapshot.reset_index(drop=True)


def kri_breach_summary(status_df: pd.DataFrame) -> pd.DataFrame:
    """
    Return a summary table: one row per site, with count of RED/AMBER KRIs
    and an overall risk score (RED=2, AMBER=1).
    """
    status_cols = [c for c in status_df.columns if c.endswith("_STATUS")]
    rows = []
    for _, row in status_df.iterrows():
        statuses = [row[c] for c in status_cols]
        n_red   = statuses.count("RED")
        n_amber = statuses.count("AMBER")
        score   = n_red * 2 + n_amber
        overall = "RED" if n_red >= 2 else ("AMBER" if n_red >= 1 or n_amber >= 3 else "OK")
        rows.append({
            "SITEID":    row["SITEID"],
            "REGION":    row["REGION"],
            "ENROLLED":  row["ENROLLED"],
            "N_RED":     n_red,
            "N_AMBER":   n_amber,
            "RISK_SCORE": score,
            "OVERALL":   overall,
        })
    df = pd.DataFrame(rows).sort_values("RISK_SCORE", ascending=False).reset_index(drop=True)
    return df


def kri_trend(kri_df: pd.DataFrame, siteid: str, kri: str) -> pd.DataFrame:
    """Return weekly trend for a specific site and KRI."""
    return kri_df[kri_df["SITEID"] == siteid][["WEEK", kri]].reset_index(drop=True)
