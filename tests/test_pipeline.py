"""
tests/test_pipeline.py — Pytest suite for RBQM Project 4 (30 tests)
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data.simulate import (
    simulate_sites, simulate_kri_data, simulate_subject_data,
    KRI_THRESHOLDS, QTL_THRESHOLDS, N_SITES, N_WEEKS,
)

# -----------------------------------------------------------------------
# Fixtures
# -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def sites():
    return simulate_sites(seed=0)

@pytest.fixture(scope="module")
def kri_data(sites):
    return simulate_kri_data(sites, seed=0)

@pytest.fixture(scope="module")
def subjects(sites):
    return simulate_subject_data(sites, seed=0)

@pytest.fixture(scope="module")
def kri_status(kri_data):
    from src.kri.kri import compute_kri_status
    return compute_kri_status(kri_data)

@pytest.fixture(scope="module")
def breach_summary(kri_status):
    from src.kri.kri import kri_breach_summary
    return kri_breach_summary(kri_status)

@pytest.fixture(scope="module")
def qtl_status(subjects):
    from src.qtl.qtl import compute_qtl_status
    return compute_qtl_status(subjects)

# -----------------------------------------------------------------------
# Data simulation (8 tests)
# -----------------------------------------------------------------------

def test_sites_count(sites):
    assert len(sites) == N_SITES

def test_sites_columns(sites):
    assert {"SITEID", "REGION", "EXPERIENCE", "TARGET_N"}.issubset(sites.columns)

def test_sites_target_n_positive(sites):
    assert (sites["TARGET_N"] > 0).all()

def test_kri_data_shape(kri_data):
    # N_SITES × N_WEEKS rows
    assert len(kri_data) == N_SITES * N_WEEKS

def test_kri_data_rates_bounded(kri_data):
    rate_cols = ["dropout_rate", "protocol_dev_rate", "ae_reporting_rate",
                 "query_rate", "lab_missing_rate", "sae_rate"]
    for col in rate_cols:
        assert kri_data[col].between(0, 1).all(), f"{col} out of [0,1]"

def test_kri_data_enrollment_frac(kri_data):
    assert kri_data["enrollment_rate"].between(0, 1).all()

def test_subjects_columns(subjects):
    assert {"USUBJID", "SITEID", "DROPOUT", "PDEV", "SAE"}.issubset(subjects.columns)

def test_subjects_binary_flags(subjects):
    for col in ["DROPOUT", "PDEV", "SAE"]:
        assert set(subjects[col].unique()).issubset({0, 1})

# -----------------------------------------------------------------------
# KRI tests (8 tests)
# -----------------------------------------------------------------------

def test_kri_status_row_count(kri_status):
    assert len(kri_status) == N_SITES

def test_kri_status_columns_present(kri_status):
    status_cols = [c for c in kri_status.columns if c.endswith("_STATUS")]
    assert len(status_cols) == len(KRI_THRESHOLDS)

def test_kri_status_values_valid(kri_status):
    status_cols = [c for c in kri_status.columns if c.endswith("_STATUS")]
    valid = {"OK", "AMBER", "RED"}
    for col in status_cols:
        assert set(kri_status[col].unique()).issubset(valid), f"Invalid status in {col}"

def test_kri_at_risk_sites_flagged(kri_status):
    """SITE003, SITE011, SITE017 should have worse overall scores."""
    from src.kri.kri import kri_breach_summary
    bs = kri_breach_summary(kri_status)
    at_risk = {"SITE003", "SITE011", "SITE017"}
    risk_scores = bs[bs["SITEID"].isin(at_risk)]["RISK_SCORE"]
    others = bs[~bs["SITEID"].isin(at_risk)]["RISK_SCORE"]
    assert risk_scores.mean() >= others.mean()

def test_breach_summary_columns(breach_summary):
    assert {"SITEID", "N_RED", "N_AMBER", "RISK_SCORE", "OVERALL"}.issubset(breach_summary.columns)

def test_breach_summary_overall_values(breach_summary):
    assert set(breach_summary["OVERALL"].unique()).issubset({"OK", "AMBER", "RED"})

def test_breach_summary_sorted(breach_summary):
    scores = breach_summary["RISK_SCORE"].tolist()
    assert scores == sorted(scores, reverse=True)

def test_kri_trend_shape(kri_data):
    from src.kri.kri import kri_trend
    trend = kri_trend(kri_data, "SITE001", "dropout_rate")
    assert len(trend) == N_WEEKS
    assert "WEEK" in trend.columns

# -----------------------------------------------------------------------
# QTL tests (6 tests)
# -----------------------------------------------------------------------

def test_qtl_status_row_count(qtl_status):
    assert len(qtl_status) == len(QTL_THRESHOLDS)

def test_qtl_status_values_valid(qtl_status):
    assert set(qtl_status["Status"].unique()).issubset({"OK", "LIMIT", "ACTION"})

def test_qtl_observed_bounded(qtl_status):
    assert qtl_status["Observed"].between(0, 1).all()

def test_qtl_by_region_shape(subjects):
    from src.qtl.qtl import qtl_by_region
    df = qtl_by_region(subjects)
    assert len(df) == subjects["REGION"].nunique()
    assert "dropout_rate" in df.columns

def test_qtl_at_risk_sites_inflate_trial_rates(subjects):
    """At-risk sites should push dropout/pdev/sae rates above the global mean of a clean trial."""
    from src.qtl.qtl import compute_qtl_status
    qtl = compute_qtl_status(subjects)
    # With at-risk sites, observed dropout or pdev should exceed 8% (clean baseline)
    dropout_obs = qtl[qtl["QTL"] == "dropout_rate"]["Observed"].values[0]
    pdev_obs    = qtl[qtl["QTL"] == "protocol_dev_rate"]["Observed"].values[0]
    assert dropout_obs > 0.08 or pdev_obs > 0.06

def test_qtl_region_rates_bounded(subjects):
    from src.qtl.qtl import qtl_by_region
    df = qtl_by_region(subjects)
    for col in ["dropout_rate", "protocol_dev_rate", "sae_rate"]:
        assert df[col].between(0, 1).all()

# -----------------------------------------------------------------------
# SPC tests (5 tests)
# -----------------------------------------------------------------------

def test_imr_limits_returns_four_values(kri_data):
    from src.spc.spc import imr_limits
    vals = kri_data[kri_data["SITEID"] == "SITE001"]["protocol_dev_rate"].values
    cl, ucl, lcl, sigma = imr_limits(vals)
    assert ucl > cl > lcl >= 0
    assert sigma > 0

def test_pchart_limits_arrays(kri_data):
    from src.spc.spc import pchart_limits
    vals = kri_data[kri_data["SITEID"] == "SITE001"]["dropout_rate"].values
    p_bar, ucl, lcl = pchart_limits(vals)
    assert (ucl >= p_bar).all()
    assert (lcl >= 0).all()

def test_plot_imr_creates_file(kri_data, tmp_path):
    from src.spc.spc import plot_imr
    site_data = kri_data[kri_data["SITEID"] == "SITE003"].sort_values("WEEK")
    p = str(tmp_path / "spc.png")
    out = plot_imr(site_data["WEEK"].values, site_data["protocol_dev_rate"].values,
                   "Test", "Rate", p)
    assert os.path.exists(out)

def test_plot_kri_heatmap_creates_file(kri_status, tmp_path):
    from src.spc.spc import plot_kri_heatmap
    p = str(tmp_path / "heatmap.png")
    out = plot_kri_heatmap(kri_status, path=p)
    assert os.path.exists(out)

def test_plot_qtl_gauges_creates_file(qtl_status, tmp_path):
    from src.spc.spc import plot_qtl_gauges
    p = str(tmp_path / "qtl.png")
    out = plot_qtl_gauges(qtl_status, path=p)
    assert os.path.exists(out)

# -----------------------------------------------------------------------
# PDF report test (3 tests)
# -----------------------------------------------------------------------

def test_pdf_report_creates_file(kri_status, breach_summary, qtl_status, tmp_path):
    from src.reports.report import build_pdf
    from src.spc.spc import plot_kri_heatmap, plot_qtl_gauges, plot_imr
    from src.data.simulate import KRI_THRESHOLDS

    figures = {}
    p_heat = str(tmp_path / "heat.png")
    plot_kri_heatmap(kri_status, path=p_heat)
    figures["kri_heatmap"] = p_heat

    p_qtl = str(tmp_path / "qtl.png")
    plot_qtl_gauges(qtl_status, path=p_qtl)
    figures["qtl_gauges"] = p_qtl

    pdf = str(tmp_path / "report.pdf")
    out = build_pdf(kri_status, breach_summary, qtl_status, figures, [], path=pdf)
    assert os.path.exists(out)

def test_pdf_report_nonzero_size(kri_status, breach_summary, qtl_status, tmp_path):
    from src.reports.report import build_pdf
    pdf = str(tmp_path / "report2.pdf")
    build_pdf(kri_status, breach_summary, qtl_status, {}, [], path=pdf)
    assert os.path.getsize(pdf) > 5_000

def test_pdf_report_red_site_count(breach_summary):
    red_sites = breach_summary[breach_summary["OVERALL"] == "RED"]["SITEID"].tolist()
    # With 3 seeded bad sites, expect at least 1 RED
    assert len(red_sites) >= 1
