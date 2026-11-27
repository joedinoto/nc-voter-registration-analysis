#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 10:32:09 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Horizontal stacked bar chart grouped by Voter Party (DEM, REP, UNA, OTHER),
with each bar stacked and shaded by the Majority/Plurality classification of
the county where those voters reside.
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
output_img_path = img_dir / "nc_party_bars_stacked_by_county_tier.png"

# 2. Load county-level counts
df = pd.read_csv(party_csv_path)

# 3. Classify each county into one of the 6 Plurality/Majority categories
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]
df["leading_party"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["leading_pct"] = df[pct_cols].max(axis=1)
df["tier"] = np.where(df["leading_pct"] >= 50.0, "Majority (≥50%)", "Plurality (<50%)")
df["county_category"] = df["leading_party"] + " " + df["tier"]

# 4. Aggregate voters per party inside each county classification
party_order = ["DEM", "REP", "UNA", "OTHER"]
category_order = [
    "DEM Majority (≥50%)",
    "DEM Plurality (<50%)",
    "REP Majority (≥50%)",
    "REP Plurality (<50%)",
    "UNA Majority (≥50%)",
    "UNA Plurality (<50%)",
]

# Rows = Voter Party (4 bars), Columns = County Classification (6 stacked segments)
matrix = (
    df.groupby("county_category")[party_order]
    .sum()
    .reindex(category_order, fill_value=0)
    .T
)

# 5. Plot horizontal stacked bars


fig, ax = plt.subplots(figsize=(14.5, 6.8), layout="constrained")

y = np.arange(len(party_order))
bar_height = 0.58
left_edges = np.zeros(len(party_order))

# Exact hex colors from your map: Dark = Majority (>=50%), Light = Plurality (<50%)
SEGMENT_STYLES = {
    "DEM Majority (≥50%)": ("#08519c", "white"),
    "DEM Plurality (<50%)": ("#9ecae1", "#111111"),
    "REP Majority (≥50%)": ("#a50f15", "white"),
    "REP Plurality (<50%)": ("#fc9272", "#111111"),
    "UNA Majority (≥50%)": ("#525252", "white"),
    "UNA Plurality (<50%)": ("#cccccc", "#111111"),
}

def format_compact(val):
    if val == 0:
        return "0"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{val / 1_000:.0f}k"
    return f"{int(val)}"

party_totals = matrix.sum(axis=1).values
max_party_total = party_totals.max()

for cat in category_order:
    fill_hex, txt_color = SEGMENT_STYLES[cat]
    counts = matrix[cat].values

    ax.barh(
        y,
        counts,
        left=left_edges,
        height=bar_height,
        color=fill_hex,
        edgecolor="#333333",
        linewidth=0.7,
        label=cat,
        zorder=3,
    )

    # Label segment inside bar if wide enough (>= 6% of longest bar)
    for idx, (val, left_pos) in enumerate(zip(counts, left_edges)):
        if val >= max_party_total * 0.06:
            ax.text(
                left_pos + val / 2.0,
                y[idx],
                format_compact(val),
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color=txt_color,
                zorder=4,
            )

    left_edges += counts

# Annotate statewide party total at the right tip of each bar
for idx, tot in enumerate(party_totals):
    ax.text(
        tot + max_party_total * 0.012,
        y[idx],
        f"Total: {format_compact(tot)}",
        ha="left",
        va="center",
        fontsize=9.5,
        fontweight="bold",
        color="#222222",
        zorder=4,
    )

# 6. Format y-axis labels, x-axis scale, and top legend
y_labels = [
    "Democratic\n(DEM)",
    "Republican\n(REP)",
    "Unaffiliated\n(UNA)",
    "Minor / Other\nParties",
]

ax.set_yticks(y)
ax.set_yticklabels(y_labels, fontsize=10.5, fontweight="bold")
ax.invert_yaxis()  # DEM at top, OTHER at bottom

ax.xaxis.set_major_formatter(
    FuncFormatter(lambda x, _: f"{x / 1_000_000:.1f}M" if x > 0 else "0")
)
ax.set_xlabel("Statewide Registered Voters (Status: A or I)", fontsize=11.5, fontweight="bold")
ax.set_xlim(0, max_party_total * 1.15)

ax.grid(axis="x", linestyle="--", alpha=0.5, color="#bbbbbb", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)


ax.legend(
    title="County Registration Classification Where Voters Reside",
    loc="lower center",
    bbox_to_anchor=(0.5, 1.02),
    ncol=3,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=9.5,
    title_fontsize=10,
)

fig.suptitle(
    "North Carolina Registered Voters by Party and County Majority/Plurality Environment",
    fontsize=14.5,
    fontweight="bold",
)



plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved party-grouped stacked bar chart to: {output_img_path}")
plt.show()
