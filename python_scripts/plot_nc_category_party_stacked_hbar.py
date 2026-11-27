#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 10:29:43 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Horizontal stacked bar chart comparing total registered voters across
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
output_img_path = img_dir / "nc_category_party_stacked_hbar.png"

# 2. Load county-level counts
df = pd.read_csv(party_csv_path)

# 3. Classify each county into one of the 6 Plurality/Majority categories
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]

df["leading_party"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["leading_pct"] = df[pct_cols].max(axis=1)
df["tier"] = np.where(df["leading_pct"] >= 50.0, "Majority (≥50%)", "Plurality (<50%)")
df["category"] = df["leading_party"] + " — " + df["tier"]

category_order = [
    "DEM — Majority (≥50%)",
    "DEM — Plurality (<50%)",
    "REP — Majority (≥50%)",
    "REP — Plurality (<50%)",
    "UNA — Majority (≥50%)",
    "UNA — Plurality (<50%)",
]

# 4. Sum voters across all four parties within each category + count counties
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

y_labels = [
    f"{cat}\n({cnt} {'county' if cnt == 1 else 'counties'})"
    for cat, cnt in zip(category_order, county_counts)
]

# 5. Plot horizontal stacked bars
fig, ax = plt.subplots(figsize=(14.5, 7.5), layout="constrained")

y = np.arange(len(category_order))
bar_height = 0.58
left_offsets = np.zeros(len(category_order), dtype=float)

PARTY_STYLES = {
    "DEM": ("#1f78b4", "Democratic (DEM)", "white"),
    "REP": ("#e31a1c", "Republican (REP)", "white"),
    "UNA": ("#636363", "Unaffiliated (UNA)", "white"),
    "OTHER": ("#33a02c", "Minor / Other Parties", "#111111"),
}

def format_compact(val):
    if val == 0:
        return ""
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{val / 1_000:.0f}k"
    return f"{int(val)}"

row_totals = grouped_voters.sum(axis=1).values
max_total = row_totals.max()
min_label_width = max_total * 0.055  # Only label segments wide enough to avoid overlap

for party in party_cols:
    color_hex, legend_label, txt_color = PARTY_STYLES[party]
    counts = grouped_voters[party].values

    ax.barh(
        y,
        counts,
        left=left_offsets,
        height=bar_height,
        color=color_hex,
        edgecolor="white",
        linewidth=1.0,
        label=legend_label,
        zorder=3,
    )

    # Center-align compact count inside segments that are wide enough
    for yi, left_x, val in zip(y, left_offsets, counts):
        if val >= min_label_width:
            ax.text(
                left_x + val / 2.0,
                yi,
                format_compact(val),
                ha="center",
                va="center",
                fontsize=9,
                fontweight="bold",
                color=txt_color,
                zorder=4,
            )

    left_offsets += counts

# Print combined total at the right tip of every bar
for yi, total_val in zip(y, row_totals):
    if total_val > 0:
        ax.text(
            total_val + max_total * 0.012,
            yi,
            f"Total: {format_compact(total_val)}",
            ha="left",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#222222",
            zorder=4,
        )

# 6. Format axes, gridlines, and legend
ax.set_yticks(y)
ax.set_yticklabels(y_labels, fontsize=10, fontweight="bold")
ax.invert_yaxis()  # Keep DEM Majority at the top

ax.xaxis.set_major_formatter(
    FuncFormatter(lambda x, _: f"{x / 1_000_000:.1f}M" if x > 0 else "0")
)
ax.set_xlabel("Registered Voters (Status: A or I)", fontsize=11.5, fontweight="bold")
ax.set_xlim(0, max_total * 1.15)  # Headroom on right for "Total:" labels

ax.grid(axis="x", linestyle="--", alpha=0.5, color="#bbbbbb", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.legend(
    title="Voter Party Affiliation",
    loc="upper right",
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)

ax.set_title(
    "North Carolina Registered Voters: Stacked Composition by County Category",
    fontsize=14.5,
    fontweight="bold",
    pad=12,
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved horizontal stacked bar chart to: {output_img_path}")
plt.show()
