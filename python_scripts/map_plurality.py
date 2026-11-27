#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 09:47:52 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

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
output_img_path = img_dir / "nc_plurality_majority_map.png"

# 2. Load cached geometry and party percentages
gdf_nc = gpd.read_parquet(nc_geo_cache)
df_party = pd.read_csv(party_csv_path, dtype={"fips": str})
map_df = gdf_nc.merge(df_party, on="fips", how="left")

# 3. Determine leading party, winning percentage, and color bucket
party_cols = ["pct_DEM", "pct_REP", "pct_UNA"]
map_df["top_col"] = map_df[party_cols].idxmax(axis=1)
map_df["top_pct"] = map_df[party_cols].max(axis=1)
map_df["is_majority"] = map_df["top_pct"] >= 50.0

# Map (leading_party_col, is_majority) -> (fill_hex, text_color, category_label)
STYLE_MAP = {
    ("pct_DEM", True): ("#08519c", "white", "DEM Majority (≥50%)"),
    ("pct_DEM", False): ("#9ecae1", "#111111", "DEM Plurality (<50%)"),
    ("pct_REP", True): ("#a50f15", "white", "REP Majority (≥50%)"),
    ("pct_REP", False): ("#fc9272", "#111111", "REP Plurality (<50%)"),
    ("pct_UNA", True): ("#525252", "white", "UNA Majority (≥50%)"),
    ("pct_UNA", False): ("#cccccc", "#111111", "UNA Plurality (<50%)"),
}

keys = list(zip(map_df["top_col"], map_df["is_majority"]))
map_df["fill_color"] = [STYLE_MAP[k][0] for k in keys]
map_df["text_color"] = [STYLE_MAP[k][1] for k in keys]
map_df["label_pt"] = map_df.geometry.representative_point()

# 4. Plot single map
fig, ax = plt.subplots(1, 1, figsize=(16, 8), layout="constrained")

map_df.plot(
    color=map_df["fill_color"],
    linewidth=0.6,
    edgecolor="#333333",
    ax=ax,
)

# Annotate winning percentage inside each county
for pt, pct, txt_color in zip(
    map_df["label_pt"], map_df["top_pct"], map_df["text_color"]
):
    ax.annotate(
        text=f"{pct:.0f}%",
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=6.5,
        fontweight="bold",
        color=txt_color,
    )

# 5. Build custom 6-category legend
legend_handles = [
    mpatches.Patch(facecolor=hex_col, edgecolor="#333333", label=lbl)
    for hex_col, _, lbl in STYLE_MAP.values()
]

ax.legend(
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

ax.set_title(
    "North Carolina Voter Registration: Plurality vs. Majority Party by County",
    fontsize=15,
    fontweight="bold",
    pad=12,
)
ax.axis("off")

plt.savefig(output_img_path, dpi=250, bbox_inches="tight")
print(f"Saved plurality/majority map to: {output_img_path}")
plt.show()
