#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 09:52:04 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Top-Two Registration Margin Map of North Carolina (DEM, REP, UNA).
Each county is colored by its largest group (Blue = DEM, Red = REP, Gray = UNA),
with shading intensity proportional to the percentage-point margin over the
second-largest group.
"""

from pathlib import Path
import geopandas as gpd
import matplotlib as mpl
from matplotlib.colors import Normalize
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# 1. File paths (reusing cached outputs from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
nc_geo_cache = output_dir / "nc_counties_2264.parquet"
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_top2_margin_map.png"

# 2. Load pre-aggregated county percentages and cached NC geometry
df = pd.read_csv(party_csv_path, dtype={"fips": str})
gdf_nc = gpd.read_parquet(nc_geo_cache)

# 3. Calculate 1st vs. 2nd place margin among DEM, REP, and UNA
groups = ["DEM", "REP", "UNA"]
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]

vals = df[pct_cols].to_numpy()
order = np.argsort(vals, axis=1)  # ascending order per county

first_idx = order[:, -1]
second_idx = order[:, -2]

df["leader"] = [groups[i] for i in first_idx]
df["runner_up"] = [groups[i] for i in second_idx]
df["top_pct"] = vals[np.arange(len(df)), first_idx]
df["second_pct"] = vals[np.arange(len(df)), second_idx]
df["margin"] = (df["top_pct"] - df["second_pct"]).round(1)

# 4. Merge with GeoDataFrame and compute label coordinates
map_df = gdf_nc.merge(df, on="fips", how="left")
map_df["label_pt"] = map_df.geometry.representative_point()

# 5. Map each county's margin to a truncated sequential colormap per leader
# Truncating avoids near-white fills on very small margins (e.g., +0.5 pts)
max_margin = map_df["margin"].max()
vmax = ((int(max_margin) // 5) + 1) * 5
norm = Normalize(vmin=0.0, vmax=vmax)

def make_truncated_cmap(cmap_name, min_val=0.22, max_val=0.92):
    base = mpl.colormaps[cmap_name]
    return mpl.colors.LinearSegmentedColormap.from_list(
        f"{cmap_name}_trunc", base(np.linspace(min_val, max_val, 256))
    )

CMAPS = {
    "DEM": make_truncated_cmap("Blues"),
    "REP": make_truncated_cmap("Reds"),
    "UNA": make_truncated_cmap("Greys"),
}

map_df["fill_rgba"] = [
    CMAPS[ldr](norm(m)) for ldr, m in zip(map_df["leader"], map_df["margin"])
]

# 6. Plot map with three stacked horizontal colorbars at the bottom
fig, ax = plt.subplots(figsize=(16, 9), layout="constrained")

map_df.plot(
    color=map_df["fill_rgba"],
    linewidth=0.6,
    edgecolor="#333333",
    ax=ax,
)

# Annotate each county with its integer margin (e.g., +14)
dark_threshold = vmax * 0.55
for pt, margin_val in zip(map_df["label_pt"], map_df["margin"]):
    lbl = f"+{margin_val:.0f}" if round(margin_val) != 0 else "0"
    txt_color = "white" if margin_val >= dark_threshold else "#111111"
    ax.annotate(
        text=lbl,
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=6.5,
        fontweight="bold",
        color=txt_color,
    )

ax.set_title(
    "North Carolina Voter Registration Margin: 1st vs. 2nd Largest Group (DEM, REP, UNA)",
    fontsize=14,
    fontweight="bold",
    pad=12,
)
ax.axis("off")

# Add 3 compact colorbars side-by-side below the map
cbar_specs = [
    ("DEM Leads (DEM − 2nd)", CMAPS["DEM"]),
    ("REP Leads (REP − 2nd)", CMAPS["REP"]),
    ("UNA Leads (UNA − 2nd)", CMAPS["UNA"]),
]

for label_txt, cmap_obj in cbar_specs:
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap_obj)
    sm.set_array([])
    cbar = fig.colorbar(
        sm,
        ax=ax,
        orientation="horizontal",
        fraction=0.025,
        pad=0.015,
        aspect=35,
    )
    cbar.set_label(f"{label_txt} (Percentage Points)", fontsize=9, fontweight="bold")
    cbar.ax.tick_params(labelsize=8)

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved top-2 margin map to: {output_img_path}")
plt.show()
