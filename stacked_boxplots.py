#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 12:50:20 2026

@author: linuxlaptop
"""

from pathlib import Path
import matplotlib.cm as cm
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
output_csv_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/output/boxplot_stats.csv"
)
output_img_path = output_csv_path.with_name("boxplot_by_median_age.png")
output_csv_path.parent.mkdir(parents=True, exist_ok=True)

CURRENT_YEAR = 2026

# 2. NC County ID (1-100) to County Name lookup
NC_COUNTIES = [
    "Alamance",
    "Alexander",
    "Alleghany",
    "Anson",
    "Ashe",
    "Avery",
    "Beaufort",
    "Bertie",
    "Bladen",
    "Brunswick",
    "Buncombe",
    "Burke",
    "Cabarrus",
    "Caldwell",
    "Camden",
    "Carteret",
    "Caswell",
    "Catawba",
    "Chatham",
    "Cherokee",
    "Chowan",
    "Clay",
    "Cleveland",
    "Columbus",
    "Craven",
    "Cumberland",
    "Currituck",
    "Dare",
    "Davidson",
    "Davie",
    "Duplin",
    "Durham",
    "Edgecombe",
    "Forsyth",
    "Franklin",
    "Gaston",
    "Gates",
    "Graham",
    "Granville",
    "Greene",
    "Guilford",
    "Halifax",
    "Harnett",
    "Haywood",
    "Henderson",
    "Hertford",
    "Hoke",
    "Hyde",
    "Iredell",
    "Jackson",
    "Johnston",
    "Jones",
    "Lee",
    "Lenoir",
    "Lincoln",
    "Macon",
    "Madison",
    "Martin",
    "McDowell",
    "Mecklenburg",
    "Mitchell",
    "Montgomery",
    "Moore",
    "Nash",
    "New Hanover",
    "Northampton",
    "Onslow",
    "Orange",
    "Pamlico",
    "Pasquotank",
    "Pender",
    "Perquimans",
    "Person",
    "Pitt",
    "Polk",
    "Randolph",
    "Richmond",
    "Robeson",
    "Rockingham",
    "Rowan",
    "Rutherford",
    "Sampson",
    "Scotland",
    "Stanly",
    "Stokes",
    "Surry",
    "Swain",
    "Transylvania",
    "Tyrrell",
    "Union",
    "Vance",
    "Wake",
    "Warren",
    "Washington",
    "Watauga",
    "Wayne",
    "Wilkes",
    "Wilson",
    "Yadkin",
    "Yancey",
]

county_lookup = pl.LazyFrame({
    "county_id": list(range(1, 101)),
    "county_name": NC_COUNTIES,
})

# 3. Scan, filter, convert birth_year to age, and aggregate counts lazily
agg_df = (
    pl.scan_csv(
        source_path,
        separator="\t",
        quote_char='"',
        ignore_errors=True,
        encoding="utf8-lossy",
    )
    .select(["county_id", "birth_year", "status_cd"])
    .filter(
        pl.col("status_cd").is_in(["A", "I"])
        & pl.col("birth_year").is_between(1900, 2008)
    )
    .with_columns((CURRENT_YEAR - pl.col("birth_year")).alias("age"))
    .group_by(["county_id", "age"])
    .agg(pl.len().alias("voter_count"))
    .join(county_lookup, on="county_id", how="left")
    .select(["county_id", "county_name", "age", "voter_count"])
    .sort(["county_name", "age"])
    .collect(engine="streaming")
)


# 4. Helper to compute exact weighted quantile from sorted (age, voter_count)
def weighted_quantile_expr(q: float, alias_name: str) -> pl.Expr:
  return (
      pl.col("age")
      .filter(pl.col("cum_voters") >= (pl.col("total_voters") * q))
      .first()
      .alias(alias_name)
  )


# Compute boxplot statistics per county (5th, 25th, 50th, 75th, 95th percentiles)
box_stats_df = (
    agg_df.sort(["county_name", "age"])
    .with_columns([
        pl.col("voter_count")
        .cum_sum()
        .over("county_name")
        .alias("cum_voters"),
        pl.col("voter_count").sum().over("county_name").alias("total_voters"),
    ])
    .group_by("county_name")
    .agg([
        pl.col("total_voters").first(),
        weighted_quantile_expr(0.05, "whislo"),
        weighted_quantile_expr(0.25, "q1"),
        weighted_quantile_expr(0.50, "med"),
        weighted_quantile_expr(0.75, "q3"),
        weighted_quantile_expr(0.95, "whishi"),
    ])
    # Sort ascending by median age (youngest at top of plot, oldest at bottom)
    .sort(["med", "q3", "county_name"], descending=[False, False, False])
)

box_stats_df.write_csv(output_csv_path)
print(f"Saved boxplot summary stats to: {output_csv_path}")

# 5. Prepare dictionaries for Matplotlib's pre-computed boxplot renderer (ax.bxp)
# Reverse list so index 0 (youngest) is plotted at the highest Y position (top of chart)
rows = box_stats_df.to_dicts()
rows_top_to_bottom = list(reversed(rows))

bxp_stats = []
y_labels = []

for r in rows_top_to_bottom:
  bxp_stats.append({
      "label": f"{r['county_name']} ({r['med']})",
      "whislo": r["whislo"],
      "q1": r["q1"],
      "med": r["med"],
      "q3": r["q3"],
      "whishi": r["whishi"],
      "fliers": [],
  })
  y_labels.append(f"{r['county_name']} ({r['med']})")

# 6. Render Horizontal Stacked Boxplot
num_counties = len(bxp_stats)
fig, ax = plt.subplots(figsize=(12, 26))

bp = ax.bxp(
    bxp_stats,
    vert=False,  # Horizontal boxes stacked vertically
    widths=0.65,
    patch_artist=True,  # Enables box fill colors
    showfliers=False,
    boxprops=dict(linewidth=0.8, edgecolor="#222222"),
    medianprops=dict(color="white", linewidth=1.8),
    whiskerprops=dict(color="#444444", linewidth=0.9),
    capprops=dict(color="#444444", linewidth=0.9),
)

# Color boxes along a gradient from youngest (top) to oldest (bottom)
colors = cm.plasma(np.linspace(0.85, 0.15, num_counties))
for patch, color in zip(bp["boxes"], colors):
  patch.set_facecolor(color)
  patch.set_alpha(0.9)

ax.set_yticks(range(1, num_counties + 1))
ax.set_yticklabels(y_labels, fontsize=8.5)
ax.set_ylim(0.2, num_counties + 0.8)
ax.set_xlim(17, 100)

ax.set_xlabel(f"Voter Age in {CURRENT_YEAR} (Years)", fontsize=12)
ax.set_title(
    "NC Voter Age Distribution by County — Sorted by Median Age Ascending"
    f" ({CURRENT_YEAR})\n"
    "(Boxes = 25th–75th Percentile, White Line = Median, Whiskers = 5th–95th"
    " Percentile)",
    fontsize=13,
    pad=15,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(axis="x", linestyle="--", alpha=0.45)

plt.tight_layout()
plt.savefig(output_img_path, dpi=200, bbox_inches="tight")
print(f"Saved boxplot image to: {output_img_path}")
plt.show()
