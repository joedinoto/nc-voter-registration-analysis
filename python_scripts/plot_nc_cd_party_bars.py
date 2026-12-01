#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 19:02:27 2026

@author: linuxlaptop
"""

from pathlib import Path
import polars as pl
import matplotlib.pyplot as plt
import numpy as np

# Paths
BASE_DIR = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data")
SUMMARY_CSV = BASE_DIR / "csv files" / "nc_party_registration_by_cd.csv"
OUTPUT_IMG = BASE_DIR / "output_images" / "nc_cd_party_composition_and_spread.png"

# Project Color Palette
COLORS = {
    "DEM": "#1f78b4",
    "REP": "#e31a1c",
    "UNA": "#636363",
    "OTHER": "#33a02c",
    "DEM_MAJ": "#08519c",
    "REP_MAJ": "#a50f15",
}


def plot_cd_composition() -> None:
    OUTPUT_IMG.parent.mkdir(parents=True, exist_ok=True)

    df = (
        pl.read_csv(SUMMARY_CSV)
        .filter(pl.col("cong_dist_abbrv") != "UNASSIGNED")
        .with_columns((pl.col("pct_DEM") - pl.col("pct_REP")).alias("margin"))
        .sort("margin", descending=False)  # Bottom-to-top so most D+ sits at top
    )

    districts = df["cong_dist_abbrv"].to_list()
    pct_dem = df["pct_DEM"].to_numpy()
    pct_rep = df["pct_REP"].to_numpy()
    pct_una = df["pct_UNA"].to_numpy()
    pct_oth = df["pct_OTHER"].to_numpy()
    margins = df["margin"].to_numpy()
    totals = df["total_voters"].to_numpy()

    y = np.arange(len(districts))

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(15, 8.5), dpi=300, gridspec_kw={"width_ratios": [2.2, 1.1]}
    )
    fig.patch.set_facecolor("white")

    # Left Panel: 100% Stacked Horizontal Bars
    ax1.barh(y, pct_dem, color=COLORS["DEM"], edgecolor="white", height=0.72, label="DEM")
    ax1.barh(y, pct_una, left=pct_dem, color=COLORS["UNA"], edgecolor="white", height=0.72, label="UNA")
    ax1.barh(
        y,
        pct_rep,
        left=pct_dem + pct_una,
        color=COLORS["REP"],
        edgecolor="white",
        height=0.72,
        label="REP",
    )
    ax1.barh(
        y,
        pct_oth,
        left=pct_dem + pct_una + pct_rep,
        color=COLORS["OTHER"],
        edgecolor="white",
        height=0.72,
        label="OTHER",
    )

    # Direct percentage annotations inside bars
    for i in range(len(districts)):
        if pct_dem[i] >= 8:
            ax1.text(pct_dem[i] / 2, y[i], f"{pct_dem[i]:.1f}%", va="center", ha="center", color="white", fontsize=8.5, fontweight="bold")
        if pct_una[i] >= 8:
            ax1.text(pct_dem[i] + pct_una[i] / 2, y[i], f"{pct_una[i]:.1f}%", va="center", ha="center", color="white", fontsize=8.5, fontweight="bold")
        if pct_rep[i] >= 8:
            ax1.text(pct_dem[i] + pct_una[i] + pct_rep[i] / 2, y[i], f"{pct_rep[i]:.1f}%", va="center", ha="center", color="white", fontsize=8.5, fontweight="bold")

    ax1.axvline(50, color="#222222", linestyle="--", linewidth=0.9, alpha=0.6)
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{d}\n({t:,})" for d, t in zip(districts, totals)], fontsize=9.5, fontweight="bold")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("Share of Registered Voters (%)", fontsize=10, fontweight="bold")
    ax1.set_title("Party Registration Share by Congressional District", fontsize=12, fontweight="bold", pad=12)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4, frameon=False, fontsize=10)

    # Right Panel: Zero-Centered Partisan Margin (pct_DEM - pct_REP)
    spread_colors = [
        COLORS["DEM_MAJ"] if m >= 10 else COLORS["DEM"] if m >= 0 else COLORS["REP_MAJ"] if m <= -10 else COLORS["REP"]
        for m in margins
    ]
    ax2.barh(y, margins, color=spread_colors, height=0.68, edgecolor="none")
    ax2.axvline(0, color="#222222", linewidth=1.1)

    max_abs = max(abs(margins.min()), abs(margins.max())) + 8
    ax2.set_xlim(-max_abs, max_abs)

    for i, m in enumerate(margins):
        label = f"D+{m:.1f}" if m > 0 else f"R+{abs(m):.1f}" if m < 0 else "EVEN"
        offset = 1.2 if m >= 0 else -1.2
        ha = "left" if m >= 0 else "right"
        ax2.text(m + offset, y[i], label, va="center", ha=ha, fontsize=8.5, fontweight="bold", color=spread_colors[i])

    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_xlabel("Partisan Registration Spread (DEM % − REP %)", fontsize=10, fontweight="bold")
    ax2.set_title("Partisan Registration Margin", fontsize=12, fontweight="bold", pad=12)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle=":", alpha=0.5)

    fig.suptitle(
        "North Carolina Voter Registration by Congressional District (2026 Active & Inactive, Ages 18+)",
        fontsize=14,
        fontweight="bold",
        y=0.97,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.94])
    plt.savefig(OUTPUT_IMG, dpi=300)
    plt.close()
    print(f"Saved chart to: {OUTPUT_IMG}")


if __name__ == "__main__":
    plot_cd_composition()
