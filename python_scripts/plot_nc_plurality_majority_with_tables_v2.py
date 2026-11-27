#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
North Carolina Plurality vs. Majority Map with appended 2x3 Topline Tables
(Leading-Group Voter Sums and County Counts) at the bottom.
"""

from pathlib import Path
import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd

# 1. File paths (reusing cached outputs from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
nc_geo_cache = output_dir / "nc_counties_2264.parquet"
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_plurality_majority_map_with_tables_v2.png"

# 2. Load cached geometry and party percentages
gdf_nc = gpd.read_parquet(nc_geo_cache)
df = pd.read_csv(party_csv_path, dtype={"fips": str})

# 3. Determine leading group, percentage, and Plurality vs. Majority tier
groups = ["DEM", "REP", "UNA"]
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]

df["leading_party"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["leading_pct"] = df[pct_cols].max(axis=1)
df["is_majority"] = df["leading_pct"] >= 50.0
df["tier"] = df["is_majority"].map(
    {True: "Majority (≥50%)", False: "Plurality (<50%)"}
)
df["leading_party_voters"] = df.apply(
    lambda row: row[row["leading_party"]], axis=1
)

# 4. Build both 2x3 Summary Tables (with Row & Column Totals)
row_order = ["Majority (≥50%)", "Plurality (<50%)"]

voter_table = (
    df.pivot_table(
        index="tier",
        columns="leading_party",
        values="leading_party_voters",
        aggfunc="sum",
        fill_value=0,
    )
    .reindex(index=row_order, columns=groups, fill_value=0)
)
voter_table["Total"] = voter_table.sum(axis=1)
voter_table.loc["Total"] = voter_table.sum(axis=0)

county_table = (
    df.pivot_table(
        index="tier",
        columns="leading_party",
        values="county_id",
        aggfunc="count",
        fill_value=0,
    )
    .reindex(index=row_order, columns=groups, fill_value=0)
)
county_table["Total"] = county_table.sum(axis=1)
county_table.loc["Total"] = county_table.sum(axis=0)

# 5. Merge map data and assign polygon colors
map_df = gdf_nc.merge(df, on="fips", how="left")

STYLE_MAP = {
    ("DEM", True): ("#08519c", "white", "DEM Majority (≥50%)"),
    ("DEM", False): ("#9ecae1", "#111111", "DEM Plurality (<50%)"),
    ("REP", True): ("#a50f15", "white", "REP Majority (≥50%)"),
    ("REP", False): ("#fc9272", "#111111", "REP Plurality (<50%)"),
    ("UNA", True): ("#525252", "white", "UNA Majority (≥50%)"),
    ("UNA", False): ("#cccccc", "#111111", "UNA Plurality (<50%)"),
}


keys = list(zip(map_df["leading_party"], map_df["is_majority"]))
map_df["fill_color"] = [STYLE_MAP[k][0] for k in keys]
map_df["text_color"] = [STYLE_MAP[k][1] for k in keys]
map_df["label_pt"] = map_df.geometry.representative_point()

# 6. Create 2-Row GridSpec Figure (Top = Map, Bottom = 2 Tables side-by-side)
fig = plt.figure(figsize=(16, 11.2), layout="constrained")
gs = fig.add_gridspec(nrows=2, ncols=2, height_ratios=[3.3, 1.0])

ax_map = fig.add_subplot(gs[0, :])
ax_tbl1 = fig.add_subplot(gs[1, 0])
ax_tbl2 = fig.add_subplot(gs[1, 1])

# --- Top Panel: Choropleth Map ---
map_df.plot(
    color=map_df["fill_color"],
    linewidth=0.6,
    edgecolor="#333333",
    ax=ax_map,
)

for pt, pct, txt_color in zip(
    map_df["label_pt"], map_df["leading_pct"], map_df["text_color"]
):
    ax_map.annotate(
        text=f"{pct:.0f}%",
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=6.5,
        fontweight="bold",
        color=txt_color,
    )

legend_handles = [
    mpatches.Patch(facecolor=hex_col, edgecolor="#333333", label=lbl)
    for hex_col, _, lbl in STYLE_MAP.values()
]

ax_map.legend(
    handles=legend_handles,
    title="Largest Registration Group (Status: A or I)",
    loc="lower left",
    ncol=3,
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=9.5,
    title_fontsize=10.5,
)

ax_map.set_title(
    "North Carolina Voter Registration: Plurality vs. Majority Party by County",
    fontsize=16,
    fontweight="bold",
    pad=10,
)
ax_map.axis("off")

# --- Helper to Style Bottom Matplotlib Tables with Matching Map Colors ---
def draw_styled_table(ax, df_table, title):
    ax.axis("off")
    ax.set_title(title, fontsize=11.5, fontweight="bold", pad=6)

    formatted_vals = df_table.map(lambda x: f"{int(x):,}").values
    tbl = ax.table(
        cellText=formatted_vals,
        rowLabels=df_table.index.tolist(),
        colLabels=df_table.columns.tolist(),
        loc="center",
        cellLoc="right",
        rowLoc="left",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9.5)
    tbl.scale(1.0, 1.55)

    n_rows, n_cols = df_table.shape
    row_tiers = {1: True, 2: False}          # r=1 -> Majority, r=2 -> Plurality
    col_parties = {0: "DEM", 1: "REP", 2: "UNA"}

    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#444444")
        cell.set_linewidth(0.7)

        # Header row (r == 0) and Row labels (c == -1)
        if r == 0 or c == -1:
            cell.set_facecolor("#eaeaea")
            cell.get_text().set_fontweight("bold")
        # Totals row (r == n_rows) and Totals column (c == n_cols - 1)
        elif r == n_rows or c == n_cols - 1:
            cell.set_facecolor("#f5f5f5")
            cell.get_text().set_fontweight("bold")
        # Core 2x3 data cells: match map fill and text contrast
        elif r in row_tiers and c in col_parties:
            fill_hex, txt_color, _ = STYLE_MAP[(col_parties[c], row_tiers[r])]
            cell.set_facecolor(fill_hex)
            cell.get_text().set_color(txt_color)
            cell.get_text().set_fontweight("bold")



draw_styled_table(
    ax_tbl1,
    voter_table,
    "Leading-Group Voters in Their Own Strongholds",
)
draw_styled_table(
    ax_tbl2,
    county_table,
    "Number of Counties by Leading Group & Tier",
)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved combined map + tables image to: {output_img_path}")
plt.show()
