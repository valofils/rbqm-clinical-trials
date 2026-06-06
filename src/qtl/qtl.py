"""
qtl.py — Quality Tolerance Limit (QTL) breach alerting

Trial-level QTL monitoring per ICH E6(R3). QTLs are evaluated on the
full subject population (not per-site). Breaches trigger escalation alerts.

Two threshold levels:
  - limit:  first-signal threshold (investigate)
  - action: confirmed breach (escalate / protocol amendment)
"""

import pandas as pd
from src.data.simulate import QTL_THRESHOLDS


def compute_qtl_status(subjects_df: pd.DataFrame) -> pd.DataFrame:
    """
    Evaluate trial-level QTL status from subject-level data.
    Returns a DataFrame with one row per QTL metric.
    """
    n_total = len(subjects_df)
    results = []

    metric_map = {
        "dropout_rate":      ("DROPOUT", "Dropout Rate"),
        "protocol_dev_rate": ("PDEV",    "Protocol Deviation Rate"),
        "sae_rate":          ("SAE",     "SAE Rate"),
    }

    for qtl_key, (col, label) in metric_map.items():
        observed = subjects_df[col].sum() / n_total
        thresh   = QTL_THRESHOLDS[qtl_key]
        limit    = thresh["limit"]
        action   = thresh["action"]

        if observed >= action:
            status = "ACTION"
        elif observed >= limit:
            status = "LIMIT"
        else:
            status = "OK"

        results.append({
            "QTL":          qtl_key,
            "Label":        label,
            "N_Subjects":   n_total,
            "Observed":     round(observed, 4),
            "Observed_Pct": f"{observed*100:.1f}%",
            "Limit":        f"{limit*100:.1f}%",
            "Action":       f"{action*100:.1f}%",
            "Status":       status,
        })

    return pd.DataFrame(results)


def qtl_by_region(subjects_df: pd.DataFrame) -> pd.DataFrame:
    """QTL metrics broken down by region."""
    rows = []
    for region, grp in subjects_df.groupby("REGION"):
        n = len(grp)
        rows.append({
            "REGION":            region,
            "N":                 n,
            "dropout_rate":      round(grp["DROPOUT"].sum() / n, 4),
            "protocol_dev_rate": round(grp["PDEV"].sum() / n, 4),
            "sae_rate":          round(grp["SAE"].sum() / n, 4),
        })
    return pd.DataFrame(rows)
