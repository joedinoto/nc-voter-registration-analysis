#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 11:58:29 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Race x Sex x Party Cross-Tabulation of North Carolina Registered Voters:
100% Horizontal Stacked Bar Chart on top + Exact Voter Count Cross-Tab Table below.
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
output_img_path = img_dir / "nc_race_sex_party_crosstab.png"
output_csv_path = csv_dir / "nc_race_sex_party_crosstab.csv"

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

# Pivot to wide table: rows = (race_code, gender_code), cols = DEM, REP, UNA, OTHER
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

# Keep standard F/M subgroups with >= 5,000 voters so chart stays crisp and readable
# (while exporting ALL combinations to CSV)
wide["race_label"] = wide["race_code"].map(RACE_LABELS).fillna(wide["race_code"])
wide["sex_label"] = wide["gender_code"].map(SEX_LABELS).fillna(wide["gender_code"])
wide["subgroup"] = wide["race_label"] + " — " + wide["sex_label"]

wide_sorted_all = wide.sort_values("Total", ascending=False).reset_index(drop=True)
wide_sorted_all.to_csv(output_csv_path, index=False)
print(f"Saved full Race x Sex x Party CSV to: {output_csv_path}")

plot_df = (
    wide[
        (wide["gender_code"].isin(["F", "M"]))
        & (wide["Total"] >= 5_000)
    ]
    .sort_values("Total", ascending=False)
    .reset_index(drop=True)
)

# 3. Create 2-Row GridSpec Figure (Top = 100% Stacked Bars, Bottom = Cross-Tab Table)
fig = plt.figure(figsize=(16.5, 13.0))
gs = fig.add_gridspec(
    nrows=2,
    ncols=1,
    height_ratios=[2.1, 1.35],
    top=0.87,
    bottom=0.04,
    left=0.17,
    right=0.97,
    hspace=0.22,
)

ax_bar = fig.add_subplot(gs[0, 0])
ax_tbl = fig.add_subplot(gs[1, 0])


# --- Top Panel: 100% Horizontal Stacked Bar Chart ---
y = np.arange(len(plot_df))
bar_height = 0.64
left_edges = np.zeros(len(plot_df))

PARTY_STYLES = {
    "DEM": ("#1f78b4", "Democratic (DEM)", "white"),
    "REP": ("#e31a1c", "Republican (REP)", "white"),
    "UNA": ("#636363", "Unaffiliated (UNA)", "white"),
    "OTHER": ("#33a02c", "Minor / Other", "#111111"),
}

for p in party_cols:
    fill_hex, legend_lbl, txt_color = PARTY_STYLES[p]
    pcts = plot_df[f"pct_{p}"].values

    ax_bar.barh(
        y,
        pcts,
        left=left_edges,
        height=bar_height,
        color=fill_hex,
        edgecolor="white",
        linewidth=0.9,
        label=legend_lbl,
        zorder=3,
    )

    # Label segment percentage inside bar if segment is >= 6.5% wide
    for yi, left_x, pct_val in zip(y, left_edges, pcts):
        if pct_val >= 6.5:
            ax_bar.text(
                left_x + pct_val / 2.0,
                yi,
                f"{pct_val:.1f}%",
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color=txt_color,
                zorder=4,
            )

    left_edges += pcts

# Y-axis labels include subgroup name + compact voter count
y_labels = [
    f"{row['subgroup']}  ({row['Total']:,})"
    for _, row in plot_df.iterrows()
]

ax_bar.set_yticks(y)
ax_bar.set_yticklabels(y_labels, fontsize=9.5, fontweight="bold")
ax_bar.invert_yaxis()  # Largest subgroup at top

ax_bar.set_xlim(0, 100)
ax_bar.xaxis.set_major_formatter(PercentFormatter(decimals=0))
ax_bar.set_xlabel("Party Registration Share Within Subgroup (%)", fontsize=11, fontweight="bold")
ax_bar.grid(axis="x", linestyle="--", alpha=0.45, color="#bbbbbb", zorder=0)
ax_bar.spines["top"].set_visible(False)
ax_bar.spines["right"].set_visible(False)

# --- Bottom Panel: Exact Voter Count Cross-Tabulation Table ---
ax_tbl.axis("off")
ax_tbl.set_title(
    "Exact Active + Inactive Registered Voter Counts by Race & Sex",
    fontsize=11.5,
    fontweight="bold",
    pad=6,
)

table_data = []
for _, row in plot_df.iterrows():
    table_data.append([
        row["subgroup"],
        f"{row['DEM']:,} ({row['pct_DEM']:.1f}%)",
        f"{row['REP']:,} ({row['pct_REP']:.1f}%)",
        f"{row['UNA']:,} ({row['pct_UNA']:.1f}%)",
        f"{row['OTHER']:,} ({row['pct_OTHER']:.1f}%)",
        f"{row['Total']:,}",
    ])

# Add Statewide Totals row across plotted subgroups
tot_dem = plot_df["DEM"].sum()
tot_rep = plot_df["REP"].sum()
tot_una = plot_df["UNA"].sum()
tot_oth = plot_df["OTHER"].sum()
tot_all = plot_df["Total"].sum()

table_data.append([
    "Plotted Subgroups Total",
    f"{tot_dem:,} ({tot_dem / tot_all * 100:.1f}%)",
    f"{tot_rep:,} ({tot_rep / tot_all * 100:.1f}%)",
    f"{tot_una:,} ({tot_una / tot_all * 100:.1f}%)",
    f"{tot_oth:,} ({tot_oth / tot_all * 100:.1f}%)",
    f"{tot_all:,}",
])

col_labels = [
    "Race × Sex Subgroup",
    "DEM Voters (%)",
    "REP Voters (%)",
    "UNA Voters (%)",
    "OTHER Voters (%)",
    "Total Voters",
]

tbl = ax_tbl.table(
    cellText=table_data,
    colLabels=col_labels,
    colWidths=[0.24, 0.16, 0.16, 0.16, 0.14, 0.14],
    loc="upper center",
    cellLoc="right",
)
tbl.auto_set_font_size(False)
tbl.set_fontsize(8.8)
tbl.scale(1.0, 1.38)

n_rows = len(table_data)
for (r, c), cell in tbl.get_celld().items():
    cell.set_edgecolor("#bbbbbb")
    cell.set_linewidth(0.7)
    if c == 0:
        cell.get_text().set_ha("left")
    if r == 0:
        cell.set_facecolor("#eaeaea")
        cell.get_text().set_fontweight("bold")
    elif r == n_rows:
        cell.set_facecolor("#f2f2f2")
        cell.get_text().set_fontweight("bold")
    else:
        cell.set_facecolor("white")

# 4. Title and Legend in Dedicated Top Band
fig.suptitle(
    "North Carolina Voter Party Affiliation by Race and Sex (Ages 18+, Status: A or I)",
    fontsize=15,
    fontweight="bold",
    y=0.97,
)

handles, labels = ax_bar.get_legend_handles_labels()
fig.legend(
    handles,
    labels,
    title="Voter Registration Group",
    loc="upper center",
    bbox_to_anchor=(0.56, 0.935),
    ncol=4,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved Race x Sex x Party chart + table to: {output_img_path}")
plt.show()
