#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 10:36:47 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pie chart of North Carolina registered voters across the six county
Plurality/Majority classifications, using the exact same color palette as the map.
"""

from pathlib import Path
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# 1. File paths (reusing cached CSV from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_county_tier_pie_chart.png"

# 2. Load county-level registration data
df = pd.read_csv(party_csv_path)

# 3. Classify each county into one of the 6 Plurality/Majority categories
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]
df["leading_party"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["leading_pct"] = df[pct_cols].max(axis=1)
df["tier"] = np.where(df["leading_pct"] >= 50.0, "Majority (≥50%)", "Plurality (<50%)")
df["category"] = df["leading_party"] + " " + df["tier"]

# 4. Aggregate total voters and county counts per category in fixed order
category_order = [
    "DEM Majority (≥50%)",
    "DEM Plurality (<50%)",
    "REP Majority (≥50%)",
    "REP Plurality (<50%)",
    "UNA Majority (≥50%)",
    "UNA Plurality (<50%)",
]

# Exact hex colors and contrast text colors from your map
CATEGORY_STYLES = {
    "DEM Majority (≥50%)": ("#08519c", "white"),
    "DEM Plurality (<50%)": ("#9ecae1", "#111111"),
    "REP Majority (≥50%)": ("#a50f15", "white"),
    "REP Plurality (<50%)": ("#fc9272", "#111111"),
    "UNA Majority (≥50%)": ("#525252", "white"),
    "UNA Plurality (<50%)": ("#cccccc", "#111111"),
}

summary = (
    df.groupby("category")
    .agg(
        total_voters=("total_voters", "sum"),
        county_count=("county_id", "count"),
    )
    .reindex(category_order, fill_value=0)
)

# Filter out 0-voter categories for wedge drawing so 0% text doesn't collide
nonzero = summary[summary["total_voters"] > 0]
sizes = nonzero["total_voters"].values
colors = [CATEGORY_STYLES[cat][0] for cat in nonzero.index]
txt_colors = [CATEGORY_STYLES[cat][1] for cat in nonzero.index]


# 5. Plot pie chart
fig, ax = plt.subplots(figsize=(12.5, 7.8), layout="constrained")

wedges, _, autotexts = ax.pie(
    sizes,
    colors=colors,
    startangle=140,
    counterclock=False,
    autopct=lambda pct: f"{pct:.1f}%" if pct >= 3.0 else "",
    pctdistance=0.72,
    wedgeprops={"edgecolor": "#333333", "linewidth": 1.0},
)

# Apply dark/light contrast to percentage labels inside each slice
for autotext, t_col in zip(autotexts, txt_colors):
    autotext.set_color(t_col)
    autotext.set_fontsize(10.5)
    autotext.set_fontweight("bold")

# 6. Build full 6-category legend with exact voter totals and county counts
grand_total = summary["total_voters"].sum()
legend_handles = []
for cat in category_order:
    hex_col, _ = CATEGORY_STYLES[cat]
    v_sum = summary.loc[cat, "total_voters"]
    c_cnt = summary.loc[cat, "county_count"]
    pct_share = (v_sum / grand_total * 100) if grand_total > 0 else 0.0
    lbl = f"{cat}: {v_sum:,} voters ({pct_share:.1f}% | {c_cnt} counties)"
    legend_handles.append(
        mpatches.Patch(facecolor=hex_col, edgecolor="#333333", label=lbl)
    )

ax.legend(
    handles=legend_handles,
    title="County Registration Classification (Status: A or I)",
    loc="center left",
    bbox_to_anchor=(0.95, 0.5),
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=9.5,
    title_fontsize=10.5,
)

fig.suptitle(
    "Share of North Carolina Registered Voters by County Majority/Plurality Type",
    fontsize=14.5,
    fontweight="bold",
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved pie chart to: {output_img_path}")
plt.show()
