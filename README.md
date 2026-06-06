# RBQM Clinical Trials

[![CI](https://github.com/valofils/rbqm-clinical-trials/actions/workflows/ci.yml/badge.svg)](https://github.com/valofils/rbqm-clinical-trials/actions)
[![Python](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-blue)](https://www.python.org/)

**Project 4 of 6** in a clinical pharma data science portfolio.

Implements a complete Risk-Based Quality Management (RBQM) monitoring system aligned with **ICH E6(R3)**, covering KRI breach detection, QTL alerting, SPC charts, and automated PDF monitoring reports.

---

## What It Does

| Component | Description | Regulatory Alignment |
|---|---|---|
| **KRI Engine** | 7 KRIs per site, AMBER/RED breach flagging | ICH E6(R3) §5.0 |
| **QTL Monitor** | Trial-level quality tolerance limits | ICH E6(R3) §5.0, E9 |
| **SPC Charts** | I-MR and p-charts, ±3σ control limits | Shewhart / FDA CAPA guidance |
| **PDF Report** | Automated monitoring report with alerts | GCP/ICH inspection-ready |

---

## Key Results (N=281 subjects, 20 sites, seed=42)

```
Sites:       20 total | 2 RED | 18 AMBER
At-risk:     SITE003, SITE011, SITE017 (seeded with poor metrics)

QTL Status:
  Dropout Rate:           10.0%  [threshold: 18% limit / 22% action]
  Protocol Deviation:      7.5%  [threshold: 12% limit / 18% action]
  SAE Rate:                5.7%  [threshold:  8% limit / 12% action]
```

---

## Outputs

| File | Description |
|---|---|
| `fig_kri_heatmap.png` | All sites × all KRIs status heatmap (green/amber/red) |
| `fig_qtl_gauges.png` | Trial-level QTL gauge bars |
| `fig_spc_SITE003/011/017.png` | I-MR SPC charts for at-risk sites |
| `rbqm_monitoring_report.pdf` | Full automated monitoring report |

---

## Project Structure

```
rbqm-clinical-trials/
├── pipeline.py
├── src/
│   ├── data/simulate.py      # 20-site synthetic trial data generator
│   ├── kri/kri.py            # KRI computation & breach flagging
│   ├── qtl/qtl.py            # QTL trial-level alerting
│   ├── spc/spc.py            # I-MR, p-chart, heatmap, QTL gauges
│   └── reports/report.py     # ReportLab PDF monitoring report
└── tests/test_pipeline.py    # 30 pytest tests
```

---

## Setup & Run

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python pipeline.py
pytest tests/ -v
```

---

## KRI Definitions (ICH E6(R3) Aligned)

| KRI | AMBER | RED | Note |
|---|---|---|---|
| Enrollment rate | <60% of target | <40% | Slow enroller |
| Dropout rate | >12% | >20% | Retention risk |
| Protocol deviation rate | >8% | >15% | Compliance risk |
| AE reporting rate | <10% | <5% | **Low = bad** (under-reporting) |
| Data query rate | >10% | >20% | Data quality |
| Lab missing rate | >8% | >15% | Completeness |
| SAE rate | >5% | >10% | Safety signal |

---

## Stack

`Python 3.10–3.12` · `pandas` · `numpy` · `scipy` · `matplotlib` · `reportlab`

---

## Portfolio

| # | Project | Skills |
|---|---|---|
| 1 | [CDISC SDTM & ADaM Builder](https://github.com/valofils/cdisc-sdtm-adam-builder) | SDTM, ADaM, define.xml |
| 2 | [TLF Automation Engine](https://github.com/valofils/tlf-automation-engine) | Tables, listings, figures |
| 3 | [Clinical Trial Statistical Analysis](https://github.com/valofils/clinical-trial-statistical-analysis) | MMRM, survival, Cox |
| **4** | **RBQM Clinical Trials** ← you are here | KRIs, QTLs, SPC, PDF |
| 5 | Patient Outcomes ML | XGBoost, SHAP |
| 6 | Clinical Data Quality Dashboard | Streamlit, plotly |
