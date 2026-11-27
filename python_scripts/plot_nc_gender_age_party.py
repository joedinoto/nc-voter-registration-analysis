#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 11:13:37 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Side-by-side multi-line chart comparing North Carolina voter party affiliation
(DEM %, REP %, UNA %, OTHER %) by single year of age (18 to 95+) for
Female vs. Male registered voters.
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
output_img_path = img_dir / "nc_gender_age_party_18_95plus.png"

# 2. Aggregate by gender_code and single year of age (18 to 95+)
gender_age_df = (
    pl.scan_parquet(demo_cube_path)
    .filter((pl.col("age") >= 18) & (pl.col("gender_code").is_in(["F", "M"])))
    .with_columns(pl.col("age").clip(upper_bound=95).alias("age_capped"))
    .group_by(["gender_code", "age_capped"])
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
    .sort(["gender_code", "age_capped"])
    .collect()
    .to_pandas()
)

# 3. Create 1x2 side-by-side figure with shared axes
fig, axes = plt.subplots(
    1, 2, figsize=(17.5, 8.0), sharey=True, sharex=True, layout="constrained"
)

LINE_STYLES = [
    ("pct_UNA", "Unaffiliated (UNA)", "#636363", 2.6, "-"),
    ("pct_DEM", "Democratic (DEM)", "#1f78b4", 2.6, "-"),
    ("pct_REP", "Republican (REP)", "#e31a1c", 2.6, "-"),
    ("pct_OTHER", "Minor / Other Parties", "#33a02c", 1.7, "--"),
]

CROSSOVER_PAIRS = [
    ("pct_UNA", "pct_REP", "UNA/REP"),
    ("pct_UNA", "pct_DEM", "UNA/DEM"),
    ("pct_DEM", "pct_REP", "DEM/REP"),
]

GENDER_PANELS = [
    ("F", "Female Voters"),
    ("M", "Male Voters"),
]

max_pct = gender_age_df[["pct_DEM", "pct_REP", "pct_UNA"]].to_numpy().max()
xticks = list(range(20, 95, 5)) + [95]

for ax, (g_code, g_title) in zip(axes, GENDER_PANELS):
    sub = gender_age_df[gender_age_df["gender_code"] == g_code].reset_index(drop=True)
    ages = sub["age_capped"].values
    group_total = int(sub["total_voters"].sum())

    # Plot the 4 party lines + end-of-line labels at 95+
    for col, label, color_hex, lw, ls in LINE_STYLES:
        vals = sub[col].values
        ax.plot(
            ages,
            vals,
            label=label,
            color=color_hex,
            linewidth=lw,
            linestyle=ls,
            zorder=4,
        )
        short_name = label.split(" ")[0] if "Minor" not in label else "OTHER"
        ax.annotate(
            text=f"{short_name}: {vals[-1]:.1f}%",
            xy=(95, vals[-1]),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=color_hex,
        )

    # Exact interpolated crossover dots and labels
    for col_a, col_b, note in CROSSOVER_PAIRS:
        ya = sub[col_a].values
        yb = sub[col_b].values
        diff = ya - yb

        sign_changes = np.flatnonzero(np.diff(np.sign(diff)) != 0)
        for idx in sign_changes:
            idx = int(idx)
            d0 = abs(diff[idx])
            d1 = abs(diff[idx + 1])
            t = d0 / (d0 + d1)

            x_cross = float(ages[idx] + t)
            y_cross = float(ya[idx] + t * (ya[idx + 1] - ya[idx]))

            ax.scatter([x_cross], [y_cross], color="#111111", s=40, zorder=5)
            ax.annotate(
                text=f"{note}\n({x_cross:.1f}y, {y_cross:.1f}%)",
                xy=(x_cross, y_cross),
                xytext=(0, 14),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color="#222222",
                bbox=dict(
                    boxstyle="round,pad=0.22",
                    facecolor="white",
                    edgecolor="#bbbbbb",
                    alpha=0.92,
                ),
                zorder=6,
            )

    ax.set_title(
        f"{g_title} (n = {group_total:,})",
        fontsize=12.5,
        fontweight="bold",
        pad=10,
    )
    ax.set_xlim(18, 103.5)
    ax.set_ylim(0, max_pct * 1.12)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) if x < 95 else "95+" for x in xticks], fontsize=9.5)
    ax.set_xlabel("Voter Age (Years, as of 2026)", fontsize=11, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.45, color="#bbbbbb", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

axes[0].yaxis.set_major_formatter(PercentFormatter(decimals=0))
axes[0].set_ylabel("Share of Registered Voters at Each Age", fontsize=11, fontweight="bold")

# Single centered legend above both panels
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(
    handles,
    labels,
    title="Voter Registration Group (Status: A or I)",
    loc="upper center",
    bbox_to_anchor=(0.5, 0.94),
    ncol=4,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)

fig.suptitle(
    "North Carolina Voter Party Affiliation by Sex and Age (18 to 95+)",
    fontsize=15,
    fontweight="bold",
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved Gender x Age x Party chart to: {output_img_path}")
plt.show()
