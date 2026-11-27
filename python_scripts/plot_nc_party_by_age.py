#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 11:03:02 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Multi-line chart of North Carolina voter party registration share
(DEM %, REP %, UNA %, OTHER %) across every single age from 18 to 95+.
"""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import polars as pl

# 1. File paths (reusing cached demographic cube)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
demo_cube_path = output_dir / "nc_demographic_cube.parquet"
output_img_path = img_dir / "nc_party_by_single_age_18_95plus.png"

# 2. Aggregate single-year age counts (top-coding 95+ and keeping ages >= 18)
age_summary = (
    pl.scan_parquet(demo_cube_path)
    .filter(pl.col("age") >= 18)
    .with_columns(pl.col("age").clip(upper_bound=95).alias("age_capped"))
    .group_by("age_capped")
    .agg([
        pl.col("voter_count").sum().alias("total_voters"),
        pl.col("voter_count").filter(pl.col("party_group") == "DEM").sum().alias("DEM"),
        pl.col("voter_count").filter(pl.col("party_group") == "REP").sum().alias("REP"),
        pl.col("voter_count").filter(pl.col("party_group") == "UNA").sum().alias("UNA"),
        pl.col("voter_count").filter(pl.col("party_group") == "OTHER").sum().alias("OTHER"),
    ])
    .with_columns([
        (pl.col(p) / pl.col("total_voters") * 100).alias(f"pct_{p}")
        for p in ["DEM", "REP", "UNA", "OTHER"]
    ])
    .sort("age_capped")
    .collect()
    .to_pandas()
)


ages = age_summary["age_capped"].values

# 3. Plot multi-line chart
fig, ax = plt.subplots(figsize=(14.5, 8.0), layout="constrained")

LINE_STYLES = [
    ("pct_UNA", "Unaffiliated (UNA)", "#636363", 2.8, "-"),
    ("pct_DEM", "Democratic (DEM)", "#1f78b4", 2.8, "-"),
    ("pct_REP", "Republican (REP)", "#e31a1c", 2.8, "-"),
    ("pct_OTHER", "Minor / Other Parties", "#33a02c", 1.8, "--"),
]

for col, label, color_hex, lw, ls in LINE_STYLES:
    vals = age_summary[col].values
    ax.plot(
        ages,
        vals,
        label=label,
        color=color_hex,
        linewidth=lw,
        linestyle=ls,
        zorder=4,
    )
    # Direct end-of-line label at Age 95+
    ax.annotate(
        text=f"{label.split(' ')[0]}: {vals[-1]:.1f}%",
        xy=(95, vals[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=color_hex,
    )

# 4. Highlight exact crossover ages between DEM, REP, and UNA
pairs = [
    ("pct_UNA", "pct_REP", "UNA / REP\nCrossover"),
    ("pct_UNA", "pct_DEM", "UNA / DEM\nCrossover"),
    ("pct_DEM", "pct_REP", "DEM / REP\nCrossover"),
]

# for col_a, col_b, note in pairs:
#     diff = age_summary[col_a].values - age_summary[col_b].values
#     # Find indices where sign flips
#     sign_changes = np.where(np.diff(np.sign(diff)) != 0)[0]
#     for idx in sign_changes:
#         x_cross = ages[idx]
#         y_cross = (age_summary[col_a].iloc[idx] + age_summary[col_b].iloc[idx]) / 2.0
#         ax.scatter(
#             [x_cross], [y_cross], color="#111111", s=45, zorder=5
#         )
#         ax.annotate(
#             text=f"{note}\n(Age {x_cross}: {y_cross:.1f}%)",
#             xy=(x_cross, y_cross),
#             xytext=(0, 16),
#             textcoords="offset points",
#             ha="center",
#             va="bottom",
#             fontsize=8.5,
#             fontweight="bold",
#             color="#222222",
#             bbox=dict(
#                 boxstyle="round,pad=0.25",
#                 facecolor="white",
#                 edgecolor="#bbbbbb",
#                 alpha=0.9,
#             ),
#             zorder=6,
#         )

for col_a, col_b, note in pairs:
    ya = age_summary[col_a].values
    yb = age_summary[col_b].values
    diff = ya - yb

    # sign_changes = np.where(np.diff(np.sign(diff)) != 0)
    # for idx in sign_changes:
    #     # Linear interpolation between age[idx] and age[idx + 1]
    #     d1 = diff[idx]
    #     d2 = diff[idx + 1]
    #     t = d1 / (d1 - d2)  # exact fraction (0.0 to 1.0) across the interval

    #     x_cross = ages[idx] + t * (ages[idx + 1] - ages[idx])
    #     y_cross = ya[idx] + t * (ya[idx + 1] - ya[idx])
    
    # sign_changes = np.where(np.diff(np.sign(diff)) != 0)
    # for idx in sign_changes:
    #     d0 = abs(diff[idx])
    #     d1 = abs(diff[idx + 1])
    #     t = d0 / (d0 + d1)

    #     x_cross = float(ages[idx] + t)
    #     y_cross = float(ya[idx] + t * (ya[idx + 1] - ya[idx]))
        
    sign_changes = np.flatnonzero(np.diff(np.sign(diff)) != 0)
    for idx in sign_changes:
        idx = int(idx)
        d0 = abs(diff[idx])
        d1 = abs(diff[idx + 1])
        t = d0 / (d0 + d1)

        x_cross = float(ages[idx] + t)
        y_cross = float(ya[idx] + t * (ya[idx + 1] - ya[idx]))

        ax.scatter(
            [x_cross], [y_cross], color="#111111", s=45, zorder=5
        )
        ax.annotate(
            text=f"{note}\n(Age {x_cross:.1f}: {y_cross:.1f}%)",
            xy=(x_cross, y_cross),
            xytext=(0, 16),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#222222",
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor="white",
                edgecolor="#bbbbbb",
                alpha=0.9,
            ),
            zorder=6,
        )







# 5. Formatting axes, milestone guides, and legend
ax.set_xlim(18, 102.5)  # Extra right margin for end-of-line labels
ax.set_ylim(0, max(age_summary[["pct_DEM", "pct_REP", "pct_UNA"]].max()) * 1.12)

xticks = [18, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95]
ax.set_xticks(xticks)
ax.set_xticklabels([str(x) if x < 95 else "95+" for x in xticks], fontsize=10)

ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
ax.set_xlabel("Voter Age (Years, as of 2026)", fontsize=11.5, fontweight="bold")
ax.set_ylabel("Share of Registered Voters at Each Age", fontsize=11.5, fontweight="bold")

ax.grid(True, linestyle="--", alpha=0.45, color="#bbbbbb", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.legend(
    title="Voter Registration Group (Status: A or I)",
    loc="lower center",
    bbox_to_anchor=(0.5, 1.01),
    ncol=4,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)


fig.suptitle(
    "North Carolina Voter Party Affiliation by Single Year of Age (18 to 95+)",
    fontsize=14.5,
    fontweight="bold",
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved age line chart to: {output_img_path}")
plt.show()
