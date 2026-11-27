#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 11:19:15 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Side-by-side multi-line chart of North Carolina voter party registration
(DEM %, REP %, UNA %, OTHER %) by single year of age (18 to 95+) for
Female vs. Male voters, with numbered intersection dots and matching
crossover tables underneath each chart.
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
output_img_path = img_dir / "nc_gender_age_party_with_tables.png"

# 2. Aggregate single-year age counts by gender_code (top-coding 95+)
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

# 3. Create 2x2 GridSpec Figure (Top = 2 Line Charts, Bottom = 2 Crossover Tables)

# 3. Create 2x2 GridSpec Figure (Explicit margins guarantee zero title/legend overlap)
fig = plt.figure(figsize=(18, 11.5))
gs = fig.add_gridspec(
    nrows=2,
    ncols=2,
    height_ratios=[3.1, 1.25],
    top=0.83,     # Leaves generous top band for suptitle + legend
    bottom=0.06,
    left=0.06,
    right=0.97,
    hspace=0.28,
    wspace=0.14,
)


ax_f = fig.add_subplot(gs[0, 0])
ax_m = fig.add_subplot(gs[0, 1], sharey=ax_f)
tbl_ax_f = fig.add_subplot(gs[1, 0])
tbl_ax_m = fig.add_subplot(gs[1, 1])

PANELS = [
    ("F", "Female Voters", ax_f, tbl_ax_f),
    ("M", "Male Voters", ax_m, tbl_ax_m),
]

LINE_STYLES = [
    ("pct_UNA", "Unaffiliated (UNA)", "#636363", 2.6, "-"),
    ("pct_DEM", "Democratic (DEM)", "#1f78b4", 2.6, "-"),
    ("pct_REP", "Republican (REP)", "#e31a1c", 2.6, "-"),
    ("pct_OTHER", "Minor / Other Parties", "#33a02c", 1.7, "--"),
]

CROSSOVER_PAIRS = [
    ("pct_UNA", "pct_REP", "UNA / REP"),
    ("pct_UNA", "pct_DEM", "UNA / DEM"),
    ("pct_DEM", "pct_REP", "DEM / REP"),
]

y_max = gender_age_df[["pct_DEM", "pct_REP", "pct_UNA"]].to_numpy().max() * 1.12
xticks = list(range(20, 95, 5)) + [95]

for g_code, g_title, ax, tbl_ax in PANELS:
    sub = gender_age_df[gender_age_df["gender_code"] == g_code].reset_index(drop=True)
    ages = sub["age_capped"].values
    n_voters = int(sub["total_voters"].sum())

    # Plot the 4 party curves
    for col, label, color_hex, lw, ls in LINE_STYLES:
        vals = sub[col].values
        ax.plot(
            ages,
            vals,
            label=label,
            color=color_hex,
            linewidth=lw,
            linestyle=ls,
            zorder=3,
        )
        # Clean end-of-line percentage readout at Age 95+
        ax.annotate(
            text=f"{vals[-1]:.1f}%",
            xy=(95, vals[-1]),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=color_hex,
        )

    # Collect all exact interpolated intersections and sort left-to-right by age
    crossings = []
    for col_a, col_b, pair_label in CROSSOVER_PAIRS:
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
            crossings.append((x_cross, y_cross, pair_label))

    crossings.sort(key=lambda item: item[0])

    # Plot compact numbered markers on the curves (no large boxes!)
    table_rows = []
    for num, (x_cross, y_cross, pair_label) in enumerate(crossings, start=1):
        ax.scatter(
            [x_cross],
            [y_cross],
            s=115,
            facecolor="#111111",
            edgecolor="white",
            linewidth=1.1,
            zorder=5,
        )
        ax.text(
            x_cross,
            y_cross,
            str(num),
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color="white",
            zorder=6,
        )
        table_rows.append([
            f"#{num}",
            pair_label,
            f"Age {x_cross:.1f}",
            f"{y_cross:.1f}%",
        ])

    # Chart formatting
    ax.set_title(
        f"{g_title} (N = {n_voters:,})",
        fontsize=12.5,
        fontweight="bold",
        pad=10,
    )
    ax.set_xlim(18, 100.5)
    ax.set_ylim(0, y_max)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) if x < 95 else "95+" for x in xticks], fontsize=9.5)
    ax.set_xlabel("Voter Age (Years, as of 2026)", fontsize=11, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.45, color="#bbbbbb", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Render crossover lookup table directly under this panel
    tbl_ax.axis("off")
    tbl_ax.set_title(
        f"{g_title}: Curve Intersection Points (Left to Right)",
        fontsize=11,
        fontweight="bold",
        pad=4,
    )

    if not table_rows:
        table_rows = [["—", "No intersections", "—", "—"]]

    tbl = tbl_ax.table(
        cellText=table_rows,
        colLabels=["Point", "Crossing Curves", "Exact Age", "Share (%)"],
        colWidths=[0.14, 0.34, 0.26, 0.26],
        loc="upper center",
        cellLoc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9.5)
    tbl.scale(1.0, 1.45)

    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#bbbbbb")
        cell.set_linewidth(0.7)
        if r == 0:
            cell.set_facecolor("#eaeaea")
            cell.get_text().set_fontweight("bold")
        elif c == 0:
            cell.set_facecolor("#f7f7f7")
            cell.get_text().set_fontweight("bold")
        else:
            cell.set_facecolor("white")

ax_f.yaxis.set_major_formatter(PercentFormatter(decimals=0))
ax_f.set_ylabel("Share of Registered Voters at Each Age", fontsize=11, fontweight="bold")


# 4. Title at y=0.97, Legend cleanly below it at y=0.925
fig.suptitle(
    "North Carolina Voter Party Affiliation by Sex and Single Year of Age (18 to 95+)",
    fontsize=15.5,
    fontweight="bold",
    y=0.97,
)

handles, labels = ax_f.get_legend_handles_labels()
fig.legend(
    handles,
    labels,
    title="Voter Registration Group (Status: A or I)",
    loc="upper center",
    bbox_to_anchor=(0.515, 0.935),
    ncol=4,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=10,
    title_fontsize=10.5,
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved Gender x Age x Party chart + tables to: {output_img_path}")
plt.show()

