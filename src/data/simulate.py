"""
simulate.py — Synthetic multi-site clinical trial data for RBQM

Generates site-level and subject-level data covering:
  - Enrollment & dropout
  - Protocol deviations
  - AE reporting rates
  - Data query rates
  - Lab missing rates
  - SAE rates

Designed to embed 2–3 "at-risk" sites for KRI/QTL breach detection.
"""

import numpy as np
import pandas as pd
from numpy.random import default_rng

N_SITES = 20
N_WEEKS = 24  # monitoring period
SEED = 42

# ICH E6(R3) aligned KRI thresholds (used in kri.py)
KRI_THRESHOLDS = {
    "enrollment_rate":      {"amber": 0.6, "red": 0.4},   # fraction of target
    "dropout_rate":         {"amber": 0.12, "red": 0.20},
    "protocol_dev_rate":    {"amber": 0.08, "red": 0.15},
    "ae_reporting_rate":    {"amber": 0.10, "red": 0.05},  # too LOW = under-reporting
    "query_rate":           {"amber": 0.10, "red": 0.20},
    "lab_missing_rate":     {"amber": 0.08, "red": 0.15},
    "sae_rate":             {"amber": 0.05, "red": 0.10},
}

# QTL thresholds (trial-level, % of subjects)
QTL_THRESHOLDS = {
    "dropout_rate":      {"limit": 0.18, "action": 0.22},
    "protocol_dev_rate": {"limit": 0.12, "action": 0.18},
    "sae_rate":          {"limit": 0.08, "action": 0.12},
}


def simulate_sites(seed: int = SEED) -> pd.DataFrame:
    """Return site-level metadata."""
    rng = default_rng(seed)
    regions = rng.choice(["NA", "EU", "APAC"], size=N_SITES, p=[0.4, 0.35, 0.25])
    experience = rng.choice(["High", "Medium", "Low"], size=N_SITES, p=[0.3, 0.5, 0.2])
    target_enroll = rng.integers(8, 25, size=N_SITES)

    sites = pd.DataFrame({
        "SITEID": [f"SITE{i:03d}" for i in range(1, N_SITES + 1)],
        "REGION": regions,
        "EXPERIENCE": experience,
        "TARGET_N": target_enroll,
    })
    return sites


def simulate_kri_data(sites: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """
    Return weekly KRI snapshots per site.
    Sites 003, 011, 017 are seeded as 'at-risk' with poor metrics.
    """
    rng = default_rng(seed)
    AT_RISK = {"SITE003", "SITE011", "SITE017"}
    records = []

    for _, site in sites.iterrows():
        sid = site["SITEID"]
        risk = sid in AT_RISK
        target = site["TARGET_N"]

        enrolled_so_far = 0
        cumulative_deviations = 0
        cumulative_dropouts = 0

        for week in range(1, N_WEEKS + 1):
            # Enrollment: at-risk sites enroll slower
            new_enroll = rng.poisson(target / 16 * (0.4 if risk else 1.0))
            enrolled_so_far = min(enrolled_so_far + new_enroll, target)
            n = max(enrolled_so_far, 1)

            # Rates — at-risk sites have worse metrics
            dropout_rate     = rng.beta(3 if risk else 1, 20 if risk else 40)
            pdev_rate        = rng.beta(4 if risk else 1, 20 if risk else 60)
            ae_rate          = rng.beta(1 if risk else 3, 30)   # low = under-reporting
            query_rate       = rng.beta(5 if risk else 2, 20 if risk else 40)
            lab_missing_rate = rng.beta(4 if risk else 1, 20 if risk else 60)
            sae_rate         = rng.beta(2 if risk else 1, 30 if risk else 60)

            enrollment_frac  = enrolled_so_far / target

            records.append({
                "SITEID":          sid,
                "REGION":          site["REGION"],
                "EXPERIENCE":      site["EXPERIENCE"],
                "WEEK":            week,
                "TARGET_N":        target,
                "ENROLLED":        enrolled_so_far,
                "enrollment_rate": round(enrollment_frac, 4),
                "dropout_rate":    round(dropout_rate, 4),
                "protocol_dev_rate": round(pdev_rate, 4),
                "ae_reporting_rate": round(ae_rate, 4),
                "query_rate":      round(query_rate, 4),
                "lab_missing_rate": round(lab_missing_rate, 4),
                "sae_rate":        round(sae_rate, 4),
                "AT_RISK_FLAG":    risk,
            })

    return pd.DataFrame(records)


def simulate_subject_data(sites: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Return subject-level data for QTL calculation."""
    rng = default_rng(seed)
    AT_RISK = {"SITE003", "SITE011", "SITE017"}
    subjects = []

    for _, site in sites.iterrows():
        sid = site["SITEID"]
        risk = sid in AT_RISK
        n = int(site["TARGET_N"] * rng.uniform(0.7, 1.0))

        for i in range(n):
            dropout = rng.random() < (0.22 if risk else 0.08)
            pdev    = rng.random() < (0.18 if risk else 0.06)
            sae     = rng.random() < (0.12 if risk else 0.04)
            subjects.append({
                "USUBJID":  f"{sid}-{i+1:03d}",
                "SITEID":   sid,
                "REGION":   site["REGION"],
                "DROPOUT":  int(dropout),
                "PDEV":     int(pdev),
                "SAE":      int(sae),
            })

    return pd.DataFrame(subjects)
