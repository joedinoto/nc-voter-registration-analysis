#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Grouped (unstacked) bar chart comparing total registered voters across
DEM, REP, UNA, and OTHER inside each of the six county plurality/majority categories.
"""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

# 1. File paths (reusing cached CSV from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_category_party_grouped_bars.png"

# 2. Load county-level counts
df = pd.read_csv(party_csv_path)

# 3. Classify each county into one of the 6 Plurality/Majority categories
lead_groups = ["DEM", "REP", "UNA"]
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]

df["leading_party"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["leading_pct"] = df[pct_cols].max(axis=1)
df["tier"] = np.where(df["leading_pct"] >= 50.0, "Majority (≥50%)", "Plurality (<50%)")
df["category"] = df["leading_party"] + "\n" + df["tier"]

# Fixed display order for the 6 categories
category_order = [
    "DEM\nMajority (≥50%)",
    "DEM\nPlurality (<50%)",
    "REP\nMajority (≥50%)",
    "REP\nPlurality (<50%)",
    "UNA\nMajority (≥50%)",
    "UNA\nPlurality (<50%)",
]

# 4. Sum voters across ALL four parties within each category + count counties
party_cols = ["DEM", "REP", "UNA", "OTHER"]

grouped_voters = (
    df.groupby("category")[party_cols]
    .sum()
    .reindex(category_order, fill_value=0)
)
county_counts = (
    df.groupby("category")["county_id"]
    .count()
    .reindex(category_order, fill_value=0)
)

# Append county counts to x-axis labels for context
x_labels = [
    f"{cat}\n({cnt} {'county' if cnt == 1 else 'counties'})"
    for cat, cnt in zip(category_order, county_counts)
]

# 5. Plot grouped (unstacked) bars
fig, ax = plt.subplots(figsize=(15, 8.5), layout="constrained")

x = np.arange(len(category_order))
n_bars = len(party_cols)
bar_width = 0.19
offsets = (np.arange(n_bars) - (n_bars - 1) / 2.0) * bar_width

PARTY_STYLES = {
    "DEM": ("#1f78b4", "Democratic (DEM)"),
    "REP": ("#e31a1c", "Republican (REP)"),
    "UNA": ("#636363", "Unaffiliated (UNA)"),
    "OTHER": ("#33a02c", "Minor / Other Parties"),
}

def format_compact(val):
    if val == 0:
        return "0"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{val / 1_000:.0f}k"
    return f"{int(val)}"

for idx, party in enumerate(party_cols):
    color_hex, legend_label = PARTY_STYLES[party]
    counts = grouped_voters[party].values

    bars = ax.bar(
        x + offsets[idx],
        counts,
        width=bar_width,
        color=color_hex,
        edgecolor="#222222",
        linewidth=0.6,
        label=legend_label,
        zorder=3,
    )

    # Annotate exact compact count above each bar
    for bar, val in zip(bars, counts):
        ax.annotate(
            text=format_compact(val),
            xy=(bar.get_x() + bar.get_width() / 2.0, val),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color="#222222",
            rotation=0 if val < 1_000_000 else 0,
        )

# 6. Formatting axes, gridlines, and legend
ax.set_xticks(x)
ax.set_xticklabels(x_labels, fontsize=10, fontweight="bold")
ax.yaxis.set_major_formatter(
    FuncFormatter(lambda y, _: f"{y / 1_000_000:.1f}M" if y > 0 else "0")
)
ax.set_ylabel("Registered Voters (Status: A or I)", fontsize=11.5, fontweight="bold")

# Add headroom above tallest bar so value labels never touch top border
ax.set_ylim(0, grouped_voters.to_numpy().max() * 1.14)

ax.grid(axis="y", linestyle="--", alpha=0.5, color="#bbbbbb", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.legend(
    title="Voter Party Affiliation",
    loc="upper left",
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)


ax.set_title(
    "North Carolina Registered Voters by Party Across County Plurality & Majority Categories",
    fontsize=14.5,
    fontweight="bold",
    pad=14,
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved grouped bar chart to: {output_img_path}")
plt.show()
