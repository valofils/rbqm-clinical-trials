"""
pipeline.py — RBQM Clinical Trials Pipeline

Usage:
    python pipeline.py [--seed 42]

Outputs (saved to outputs/):
    - sites.csv, kri_data.csv, subjects.csv
    - kri_status.csv, kri_breach_summary.csv
    - qtl_status.csv, qtl_by_region.csv
    - fig_kri_heatmap.png
    - fig_qtl_gauges.png
    - fig_spc_SITE003.png, fig_spc_SITE011.png, fig_spc_SITE017.png
    - rbqm_monitoring_report.pdf
"""

import argparse
import os
import time
import numpy as np

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)
AT_RISK_SITES = ["SITE003", "SITE011", "SITE017"]


def _log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main(seed: int = 42):
    # ------------------------------------------------------------------ #
    # 1. Simulate data
    # ------------------------------------------------------------------ #
    _log("Simulating site and subject data...")
    from src.data.simulate import simulate_sites, simulate_kri_data, simulate_subject_data

    sites    = simulate_sites(seed=seed)
    kri_data = simulate_kri_data(sites, seed=seed)
    subjects = simulate_subject_data(sites, seed=seed)

    sites.to_csv(os.path.join(OUTPUT_DIR, "sites.csv"), index=False)
    kri_data.to_csv(os.path.join(OUTPUT_DIR, "kri_data.csv"), index=False)
    subjects.to_csv(os.path.join(OUTPUT_DIR, "subjects.csv"), index=False)
    _log(f"  Sites: {len(sites)} | KRI rows: {len(kri_data)} | Subjects: {len(subjects)}")

    # ------------------------------------------------------------------ #
    # 2. KRI status
    # ------------------------------------------------------------------ #
    _log("Computing KRI status...")
    from src.kri.kri import compute_kri_status, kri_breach_summary

    kri_status = compute_kri_status(kri_data)
    breach_summary = kri_breach_summary(kri_status)

    kri_status.to_csv(os.path.join(OUTPUT_DIR, "kri_status.csv"), index=False)
    breach_summary.to_csv(os.path.join(OUTPUT_DIR, "kri_breach_summary.csv"), index=False)
    _log(f"  RED sites: {(breach_summary['OVERALL']=='RED').sum()} | AMBER: {(breach_summary['OVERALL']=='AMBER').sum()}")

    # ------------------------------------------------------------------ #
    # 3. QTL status
    # ------------------------------------------------------------------ #
    _log("Computing QTL status...")
    from src.qtl.qtl import compute_qtl_status, qtl_by_region

    qtl_status = compute_qtl_status(subjects)
    qtl_region = qtl_by_region(subjects)

    qtl_status.to_csv(os.path.join(OUTPUT_DIR, "qtl_status.csv"), index=False)
    qtl_region.to_csv(os.path.join(OUTPUT_DIR, "qtl_by_region.csv"), index=False)
    for _, row in qtl_status.iterrows():
        _log(f"  QTL {row['Label']}: {row['Observed_Pct']} [{row['Status']}]")

    # ------------------------------------------------------------------ #
    # 4. Figures
    # ------------------------------------------------------------------ #
    _log("Generating figures...")
    from src.spc.spc import plot_kri_heatmap, plot_qtl_gauges, plot_imr
    from src.data.simulate import KRI_THRESHOLDS

    figures = {}

    p_heat = plot_kri_heatmap(kri_status, path=os.path.join(OUTPUT_DIR, "fig_kri_heatmap.png"))
    figures["kri_heatmap"] = p_heat
    _log(f"  Saved: {p_heat}")

    p_qtl = plot_qtl_gauges(qtl_status, path=os.path.join(OUTPUT_DIR, "fig_qtl_gauges.png"))
    figures["qtl_gauges"] = p_qtl
    _log(f"  Saved: {p_qtl}")

    # SPC charts for at-risk sites
    for site in AT_RISK_SITES:
        site_data = kri_data[kri_data["SITEID"] == site].sort_values("WEEK")
        weeks  = site_data["WEEK"].values
        values = site_data["protocol_dev_rate"].values
        p_spc = os.path.join(OUTPUT_DIR, f"fig_spc_{site}.png")
        plot_imr(
            weeks, values,
            title=f"SPC I-MR Chart — Protocol Deviation Rate | {site}",
            ylabel="Protocol Deviation Rate",
            path=p_spc,
            threshold_red=KRI_THRESHOLDS["protocol_dev_rate"]["red"],
        )
        figures[f"spc_{site}"] = p_spc
        _log(f"  Saved: {p_spc}")

    # ------------------------------------------------------------------ #
    # 5. PDF report
    # ------------------------------------------------------------------ #
    _log("Building PDF monitoring report...")
    from src.reports.report import build_pdf

    pdf_path = build_pdf(
        kri_status_df=kri_status,
        breach_summary_df=breach_summary,
        qtl_df=qtl_status,
        figures=figures,
        at_risk_sites=AT_RISK_SITES,
    )
    _log(f"  Saved: {pdf_path}")
    _log("Pipeline complete. All outputs in outputs/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(seed=args.seed)
