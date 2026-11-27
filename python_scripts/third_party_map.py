#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:28:37 2026

@author: linuxlaptop
"""

import io
from pathlib import Path
import zipfile
import geopandas as gpd
import matplotlib.pyplot as plt
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
shapefile_zip_path = Path(
    "/home/linuxlaptop/Documents/Python"
    " ExperimentsShapefile/cb_2025_us_all_500k.zip"
)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
output_dir.mkdir(parents=True, exist_ok=True)

extracted_dir = output_dir / "nc_shapefile_extracted"
output_csv_path = csv_dir / "nc_minor_parties_by_county.csv"
output_img_1x2 = img_dir / "nc_minor_parties_LIB_GRE_1x2.png"
output_img_2x2 = img_dir / "nc_minor_parties_NLB_CST_WTP_2x2.png"

# 2. NC County ID (1-100) to County Name and 5-digit FIPS code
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
    "fips": [f"37{2 * i - 1:03d}" for i in range(1, 101)],
})

# 3. Scan all active/inactive voters and calculate minor party percentages
raw_counts = (
    pl.scan_csv(
        source_path,
        separator="\t",
        quote_char='"',
        ignore_errors=True,
        encoding="utf8-lossy",
    )
    .select(["county_id", "party_cd", "status_cd"])
    .filter(pl.col("status_cd").is_in(["A", "I"]))
    .with_columns(
        pl.col("party_cd")
        .str.strip_chars()
        .replace({"GRN": "GRE", "NST": "CST"})
        .alias("party_clean")
    )
    .group_by(["county_id", "party_clean"])
    .agg(pl.len().alias("voters"))
    .collect(engine="streaming")
)

county_totals = raw_counts.group_by("county_id").agg(
    pl.col("voters").sum().alias("total_voters")
)

target_parties = ["LIB", "GRE", "NLB", "CST", "WTP"]

minor_wide = (
    raw_counts.filter(pl.col("party_clean").is_in(target_parties))
    .pivot(index="county_id", on="party_clean", values="voters")
    .join(county_lookup.collect(), on="county_id", how="right")
    .join(county_totals, on="county_id", how="left")
    .fill_null(0)
)

for p in target_parties:
  if p not in minor_wide.columns:
    minor_wide = minor_wide.with_columns(pl.lit(0).alias(p))

minor_wide = minor_wide.with_columns([
    (pl.col(p) / pl.col("total_voters") * 100).round(3).alias(f"pct_{p}")
    for p in target_parties
]).sort("county_id")

minor_wide.write_csv(output_csv_path)
print(f"Saved minor party county statistics to: {output_csv_path}")

# 4. Load NC County boundaries from extracted shapefile (or unpack from ZIP if missing)
shp_files = list(extracted_dir.glob("*county*.shp"))

if not shp_files:
  extracted_dir.mkdir(parents=True, exist_ok=True)
  with zipfile.ZipFile(shapefile_zip_path, "r") as outer_zip:
    county_zips = [
        n
        for n in outer_zip.namelist()
        if "county" in n.lower() and n.endswith(".zip")
    ]
    if county_zips:
      with zipfile.ZipFile(
          io.BytesIO(outer_zip.read(county_zips[0])), "r"
      ) as inner_zip:
        inner_zip.extractall(extracted_dir)
    else:
      outer_zip.extractall(extracted_dir)
  shp_files = list(extracted_dir.glob("*county*.shp"))

gdf_all = gpd.read_file(shp_files[0])
gdf_nc = gdf_all[gdf_all["STATEFP"] == "37"].copy()
gdf_nc["fips"] = gdf_nc["GEOID"].astype(str)
gdf_nc = gdf_nc.to_crs(epsg=2264)

map_df = gdf_nc.merge(minor_wide.to_pandas(), on="fips", how="left")


# 5. Helper function to draw a single county choropleth panel
def plot_party_panel(ax, col_name, title, cmap_name):
  vmin = 0.0
  vmax = map_df[col_name].max()
  if vmax == 0:
    vmax = 0.1

  map_df.plot(
      column=col_name,
      cmap=cmap_name,
      vmin=vmin,
      vmax=vmax,
      linewidth=0.5,
      edgecolor="#444444",
      legend=True,
      legend_kwds={
          "label": "% of County Registered Voters (Status: A or I)",
          "orientation": "horizontal",
          "shrink": 0.65,
          "pad": 0.02,
          "aspect": 30,
      },
      ax=ax,
  )

  threshold = vmax * 0.60
  for _, row in map_df.iterrows():
    pt = row["geometry"].representative_point()
    val = row[col_name]
    text_color = "white" if val >= threshold else "#111111"
    ax.annotate(
        text=f"{val:.2f}",
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=5.2,
        fontweight="bold",
        color=text_color,
    )

  ax.set_title(title, fontsize=13, fontweight="bold", pad=8)
  ax.axis("off")


# 6. Figure 1: 2x1 Vertical Map for LIB and GRE (GRN)
output_img_2x1 = img_dir / "nc_minor_parties_LIB_GRE_2x1.png"
fig1, axes1 = plt.subplots(2, 1, figsize=(15, 13))

panels_2x1 = [
    ("pct_LIB", "Libertarian Party (LIB)", "YlOrBr"),
    ("pct_GRE", "Green Party (GRE / GRN)", "Greens"),
]

for ax, (col, title, cmap) in zip(axes1, panels_2x1):
  plot_party_panel(ax, col, title, cmap)

fig1.suptitle(
    "North Carolina Minor Party Registration Share: Libertarian & Green"
    " (Status: A or I)",
    fontsize=15,
    fontweight="bold",
    y=0.98,
)
plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(output_img_2x1, dpi=250, bbox_inches="tight")
print(f"Saved 2x1 map to: {output_img_2x1}")
plt.show()


# 7. Figure 2: 2x2 Map for NLB, CST (NST), and WTP (with 4th slot hidden)
fig2, axes2 = plt.subplots(2, 2, figsize=(22, 11))
axes2_flat = axes2.flatten()

panels_2x2 = [
    ("pct_NLB", "No Labels Party (NLB)", "PuBu"),
    ("pct_CST", "Constitution Party (CST / NST)", "OrRd"),
    ("pct_WTP", "We The People Party (WTP)", "BuPu"),
]

for ax, (col, title, cmap) in zip(axes2_flat[:3], panels_2x2):
  plot_party_panel(ax, col, title, cmap)

axes2_flat[3].axis("off")

fig2.suptitle(
    "North Carolina Minor Party Registration Share: No Labels, Constitution &"
    " We The People (Status: A or I)",
    fontsize=15,
    fontweight="bold",
    y=0.98,
)
plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(output_img_2x2, dpi=250, bbox_inches="tight")
print(f"Saved 2x2 map to: {output_img_2x2}")
plt.show()

