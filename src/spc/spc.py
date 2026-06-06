"""
spc.py — Statistical Process Control (SPC) charts for RBQM

Implements:
  - I-MR (Individuals + Moving Range) chart — for site-level KRI trends
  - p-chart — for proportion KRIs (dropout, deviation rates)

Control limits: ±3σ (99.73% — standard Shewhart rules).
Points beyond limits flagged as special-cause variation.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os

OUTPUT_DIR = "outputs"


def _ensure():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# I-MR Chart
# ---------------------------------------------------------------------------

def imr_limits(values: np.ndarray):
    """Return CL, UCL, LCL for I-MR chart."""
    mr = np.abs(np.diff(values))
    mr_bar = mr.mean()
    x_bar = values.mean()
    d2 = 1.128
    sigma = mr_bar / d2
    ucl = x_bar + 3 * sigma
    lcl = max(x_bar - 3 * sigma, 0.0)
    return x_bar, ucl, lcl, sigma


def plot_imr(weeks: np.ndarray, values: np.ndarray, title: str,
             ylabel: str, path: str, threshold_red: float = None,
             low_is_bad: bool = False) -> str:
    _ensure()
    cl, ucl, lcl = imr_limits(values)[:3]
    lcl = max(lcl, 0)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_facecolor("#fafafa")

    ax.plot(weeks, values, marker="o", color="#2166ac", linewidth=1.8, markersize=5, label="Observed")
    ax.axhline(cl,  color="green",  linewidth=1.2, linestyle="-",  label=f"CL={cl:.3f}")
    ax.axhline(ucl, color="#d6604d", linewidth=1.2, linestyle="--", label=f"UCL={ucl:.3f}")
    ax.axhline(lcl, color="#d6604d", linewidth=1.2, linestyle="--", label=f"LCL={lcl:.3f}")

    if threshold_red is not None:
        ax.axhline(threshold_red, color="red", linewidth=1.0, linestyle=":",
                   label=f"RED threshold={threshold_red:.2f}")

    # Flag out-of-control points
    for wk, val in zip(weeks, values):
        ooc = val > ucl or (not low_is_bad and val < lcl) or (low_is_bad and val < lcl)
        if val > ucl or val < max(lcl, 0):
            ax.scatter(wk, val, color="red", zorder=5, s=60)

    ax.set_xlabel("Week", fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# p-Chart (proportion defective)
# ---------------------------------------------------------------------------

def pchart_limits(proportions: np.ndarray, n_per_point: np.ndarray = None):
    """Return CL, UCL[], LCL[] for p-chart. n_per_point defaults to 1 (use mean)."""
    p_bar = proportions.mean()
    if n_per_point is None:
        n_per_point = np.ones(len(proportions)) * len(proportions)
    sigma = np.sqrt(p_bar * (1 - p_bar) / n_per_point)
    ucl = p_bar + 3 * sigma
    lcl = np.maximum(p_bar - 3 * sigma, 0)
    return p_bar, ucl, lcl


def plot_pchart(weeks: np.ndarray, proportions: np.ndarray,
                title: str, ylabel: str, path: str,
                threshold_red: float = None) -> str:
    _ensure()
    p_bar, ucl_arr, lcl_arr = pchart_limits(proportions)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_facecolor("#fafafa")

    ax.plot(weeks, proportions, marker="o", color="#2166ac", linewidth=1.8, markersize=5, label="Observed")
    ax.axhline(p_bar, color="green", linewidth=1.2, linestyle="-", label=f"p̄={p_bar:.3f}")
    ax.plot(weeks, ucl_arr, color="#d6604d", linewidth=1.2, linestyle="--", label="UCL (3σ)")
    ax.plot(weeks, lcl_arr, color="#d6604d", linewidth=1.2, linestyle="--", label="LCL (3σ)")

    if threshold_red is not None:
        ax.axhline(threshold_red, color="red", linewidth=1.0, linestyle=":",
                   label=f"RED={threshold_red:.2f}")

    # Flag out-of-control
    for wk, val, ucl, lcl in zip(weeks, proportions, ucl_arr, lcl_arr):
        if val > ucl or val < lcl:
            ax.scatter(wk, val, color="red", zorder=5, s=60)

    ax.set_xlabel("Week", fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    ax.set_ylim(bottom=0)

    plt.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# KRI Heatmap (all sites × all KRIs)
# ---------------------------------------------------------------------------

def plot_kri_heatmap(status_df: pd.DataFrame, path: str = None) -> str:
    _ensure()
    path = path or os.path.join(OUTPUT_DIR, "fig_kri_heatmap.png")

    kri_cols = [c for c in status_df.columns if c.endswith("_STATUS")]
    kri_labels = [c.replace("_STATUS", "").replace("_", " ").title() for c in kri_cols]
    sites = status_df["SITEID"].tolist()

    color_map = {"OK": 0, "AMBER": 1, "RED": 2}
    matrix = status_df[kri_cols].apply(lambda col: col.map(color_map)).fillna(0).values

    fig, ax = plt.subplots(figsize=(max(10, len(kri_cols) * 1.4), max(6, len(sites) * 0.45)))
    cmap = matplotlib.colors.ListedColormap(["#4dac26", "#f4a582", "#d6604d"])
    bounds = [-0.5, 0.5, 1.5, 2.5]
    norm = matplotlib.colors.BoundaryNorm(bounds, cmap.N)

    im = ax.imshow(matrix, aspect="auto", cmap=cmap, norm=norm)
    ax.set_xticks(range(len(kri_labels)))
    ax.set_xticklabels(kri_labels, rotation=35, ha="right", fontsize=9)
    ax.set_yticks(range(len(sites)))
    ax.set_yticklabels(sites, fontsize=8)

    # Annotate cells
    for i in range(len(sites)):
        for j in range(len(kri_cols)):
            status = status_df[kri_cols[j]].iloc[i]
            ax.text(j, i, status[0], ha="center", va="center", fontsize=7,
                    color="white" if status == "RED" else "black", fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, ticks=[0, 1, 2], shrink=0.6)
    cbar.ax.set_yticklabels(["OK", "AMBER", "RED"])
    ax.set_title("KRI Status Heatmap — All Sites (Latest Snapshot)", fontsize=13, fontweight="bold")

    plt.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# QTL gauge chart
# ---------------------------------------------------------------------------

def plot_qtl_gauges(qtl_df: pd.DataFrame, path: str = None) -> str:
    _ensure()
    path = path or os.path.join(OUTPUT_DIR, "fig_qtl_gauges.png")

    n = len(qtl_df)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4))
    if n == 1:
        axes = [axes]

    status_colors = {"OK": "#4dac26", "LIMIT": "#f4a582", "ACTION": "#d6604d"}

    for ax, (_, row) in zip(axes, qtl_df.iterrows()):
        obs   = row["Observed"]
        limit = float(row["Limit"].strip("%")) / 100
        action = float(row["Action"].strip("%")) / 100
        color = status_colors.get(row["Status"], "grey")

        # Simple bar gauge
        ax.barh(0, action, height=0.4, color="#d6604d", alpha=0.25)
        ax.barh(0, limit,  height=0.4, color="#f4a582", alpha=0.4)
        ax.barh(0, obs,    height=0.4, color=color, alpha=0.9)
        ax.axvline(limit,  color="#f4a582", linewidth=2, linestyle="--")
        ax.axvline(action, color="#d6604d", linewidth=2, linestyle="--")

        ax.set_xlim(0, max(action * 1.3, obs * 1.2))
        ax.set_yticks([])
        ax.set_xlabel("Rate", fontsize=10)
        ax.set_title(f"{row['Label']}\n{row['Observed_Pct']} [{row['Status']}]",
                     fontsize=11, fontweight="bold", color=color)
        ax.grid(axis="x", alpha=0.3)

    fig.suptitle("QTL Status — Trial Level", fontsize=13, fontweight="bold")
    plt.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path
