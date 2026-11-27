#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 12:01:52 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Grouped (side-by-side) horizontal bar chart comparing North Carolina voter
party shares (DEM %, REP %, UNA %, OTHER %) across Race x Sex subgroups.
"""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
import polars as pl

# 1. File paths (reusing cached demographic cube)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
demo_cube_path = output_dir / "nc_demographic_cube.parquet"
output_img_path = img_dir / "nc_race_sex_party_grouped_hbar.png"

# 2. Aggregate Race x Sex x Party from cached demographic cube
RACE_LABELS = {
    "W": "White",
    "B": "Black",
    "A": "Asian",
    "I": "American Indian",
    "M": "Two+ Races",
    "O": "Other Race",
    "P": "Pacific Islander",
    "U": "Undesignated Race",
}

SEX_LABELS = {
    "F": "Women",
    "M": "Men",
    "U": "Undesignated Sex",
}

raw_agg = (
    pl.scan_parquet(demo_cube_path)
    .filter(pl.col("age") >= 18)
    .group_by(["race_code", "gender_code", "party_group"])
    .agg(pl.col("voter_count").sum().alias("voters"))
    .collect()
    .to_pandas()
)

party_cols = ["DEM", "REP", "UNA", "OTHER"]
wide = (
    raw_agg.pivot(
        index=["race_code", "gender_code"],
        columns="party_group",
        values="voters",
    )
    .fillna(0)
    .reindex(columns=party_cols, fill_value=0)
    .astype(int)
    .reset_index()
)

wide["Total"] = wide[party_cols].sum(axis=1)
for p in party_cols:
    wide[f"pct_{p}"] = wide[p] / wide["Total"] * 100.0

wide["race_label"] = wide["race_code"].map(RACE_LABELS).fillna(wide["race_code"])
wide["sex_label"] = wide["gender_code"].map(SEX_LABELS).fillna(wide["gender_code"])
wide["subgroup"] = wide["race_label"] + " — " + wide["sex_label"]

# Keep Female and Male subgroups with >= 5,000 voters, sorted by total size
plot_df = (
    wide[(wide["gender_code"].isin(["F", "M"])) & (wide["Total"] >= 5_000)]
    .sort_values("Total", ascending=False)
    .reset_index(drop=True)
)

# 3. Create tall single-panel figure with dedicated top header space
fig, ax = plt.subplots(figsize=(15.5, 13.5))
fig.subplots_adjust(top=0.88, bottom=0.06, left=0.19, right=0.96)

y = np.arange(len(plot_df))
n_bars = len(party_cols)
bar_height = 0.19
offsets = (np.arange(n_bars) - (n_bars - 1) / 2.0) * bar_height

# Subtle alternating row bands so each 4-bar cluster reads clearly
for idx in range(len(plot_df)):
    if idx % 2 == 1:
        ax.axhspan(idx - 0.46, idx + 0.46, color="#f6f6f6", zorder=0)

PARTY_STYLES = {
    "DEM": ("#1f78b4", "Democratic (DEM)"),
    "REP": ("#e31a1c", "Republican (REP)"),
    "UNA": ("#636363", "Unaffiliated (UNA)"),
    "OTHER": ("#33a02c", "Minor / Other Parties"),
}

for idx, p in enumerate(party_cols):
    color_hex, legend_lbl = PARTY_STYLES[p]
    pcts = plot_df[f"pct_{p}"].values

    bars = ax.barh(
        y + offsets[idx],
        pcts,
        height=bar_height,
        color=color_hex,
        edgecolor="#222222",
        linewidth=0.5,
        label=legend_lbl,
        zorder=3,
    )

    # Print exact percentage at the right tip of every bar
    for bar, val in zip(bars, pcts):
        ax.annotate(
            text=f"{val:.1f}%",
            xy=(val, bar.get_y() + bar.get_height() / 2.0),
            xytext=(4, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color="#222222",
            zorder=4,
        )

# 4. Format axes, gridlines, title, and legend
y_labels = [
    f"{row['subgroup']}\n({row['Total']:,} voters)"
    for _, row in plot_df.iterrows()
]

ax.set_yticks(y)
ax.set_yticklabels(y_labels, fontsize=9.5, fontweight="bold")
ax.invert_yaxis()  # Largest subgroup at top

max_pct = plot_df[[f"pct_{p}" for p in party_cols]].to_numpy().max()
ax.set_xlim(0, max_pct * 1.12)
ax.xaxis.set_major_formatter(PercentFormatter(decimals=0))
ax.set_xlabel("Party Registration Share Within Subgroup (%)", fontsize=11.5, fontweight="bold")

ax.grid(axis="x", linestyle="--", alpha=0.45, color="#bbbbbb", zorder=1)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.suptitle(
    "North Carolina Voter Party Affiliation by Race and Sex (Ages 18+, Status: A or I)",
    fontsize=15,
    fontweight="bold",
    y=0.97,
)

handles, labels = ax.get_legend_handles_labels()
fig.legend(
    handles,
    labels,
    title="Voter Registration Group",
    loc="upper center",
    bbox_to_anchor=(0.56, 0.94),
    ncol=4,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved grouped horizontal bar chart to: {output_img_path}")
plt.show()
