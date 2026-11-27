#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:21:48 2026

@author: linuxlaptop
"""

from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
output_dir.mkdir(parents=True, exist_ok=True)

nc_geojson_cache = output_dir / "nc_counties.geojson"
output_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_party_choropleth_grid.png"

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

# 3. Scan and aggregate party_cd counts per county in Polars
party_counts = (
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
        pl.when(pl.col("party_cd").is_in(["DEM", "REP", "UNA"]))
        .then(pl.col("party_cd"))
        .otherwise(pl.lit("OTHER"))
        .alias("party_group")
    )
    .group_by(["county_id", "party_group"])
    .agg(pl.len().alias("voters"))
    .join(county_lookup, on="county_id", how="left")
    .collect(engine="streaming")
)

# 4. Pivot to wide format and compute exact percentages per county
party_wide = (
    party_counts.pivot(
        index=["county_id", "county_name", "fips"],
        on="party_group",
        values="voters",
    )
    .fill_null(0)
    .with_columns(
        (
            pl.col("DEM") + pl.col("REP") + pl.col("UNA") + pl.col("OTHER")
        ).alias("total_voters")
    )
    .with_columns([
        (pl.col("DEM") / pl.col("total_voters") * 100).round(2).alias("pct_DEM"),
        (pl.col("REP") / pl.col("total_voters") * 100).round(2).alias("pct_REP"),
        (pl.col("UNA") / pl.col("total_voters") * 100).round(2).alias("pct_UNA"),
        (pl.col("OTHER") / pl.col("total_voters") * 100)
        .round(2)
        .alias("pct_OTHER"),
    ])
    .sort("county_id")
)

party_wide.write_csv(output_csv_path)
print(f"Saved county party percentages to: {output_csv_path}")

import io
import zipfile

# 5. Load NC County boundaries from extracted Census shapefile (or zip)
shapefile_zip_path = Path(
    "/home/linuxlaptop/Documents/Python"
    " ExperimentsShapefile/cb_2025_us_all_500k.zip"
)
extracted_dir = output_dir / "nc_shapefile_extracted"

if not nc_geojson_cache.exists():
  shp_files = list(extracted_dir.glob("*county*.shp"))

  # If not extracted yet, unpack from the Census ZIP automatically
  if not shp_files:
    extracted_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(shapefile_zip_path, "r") as outer_zip:
      names = outer_zip.namelist()
      county_zips = [
          n for n in names if "county" in n.lower() and n.endswith(".zip")
      ]
      if county_zips:
        inner_bytes = outer_zip.read(county_zips[0])
        with zipfile.ZipFile(io.BytesIO(inner_bytes), "r") as inner_zip:
          inner_zip.extractall(extracted_dir)
      else:
        outer_zip.extractall(extracted_dir)
    shp_files = list(extracted_dir.glob("*county*.shp"))

  gdf_all = gpd.read_file(shp_files[0])
  gdf_nc = gdf_all[gdf_all["STATEFP"] == "37"].copy()
  gdf_nc["fips"] = gdf_nc["GEOID"].astype(str)
  gdf_nc.to_file(nc_geojson_cache, driver="GeoJSON")
else:
  gdf_nc = gpd.read_file(nc_geojson_cache)

# Reproject to NC State Plane (EPSG:2264) and merge party percentages
gdf_nc = gdf_nc.to_crs(epsg=2264)
map_df = gdf_nc.merge(party_wide.to_pandas(), on="fips", how="left")



# 6. Build 2x2 Multi-Choropleth Grid
panels = [
    ("pct_DEM", "Democratic (DEM)", "Blues"),
    ("pct_REP", "Republican (REP)", "Reds"),
    ("pct_UNA", "Unaffiliated (UNA)", "Purples"),
    ("pct_OTHER", "Minor / Other Parties (LIB, GRE, CST, etc.)", "YlGn"),
]

fig, axes = plt.subplots(2, 2, figsize=(22, 11))
axes = axes.flatten()

for ax, (col_name, title, cmap_name) in zip(axes, panels):
  vmin = map_df[col_name].min()
  vmax = map_df[col_name].max()

  map_df.plot(
      column=col_name,
      cmap=cmap_name,
      vmin=vmin,
      vmax=vmax,
      linewidth=0.5,
      edgecolor="#444444",
      legend=True,
      legend_kwds={
          "label": "% of Registered Voters (Status: A or I)",
          "orientation": "horizontal",
          "shrink": 0.55,
          "pad": 0.02,
          "aspect": 30,
      },
      ax=ax,
  )

  # Annotate rounded percentage inside each county
  threshold = vmin + (vmax - vmin) * 0.62
  for _, row in map_df.iterrows():
    pt = row["geometry"].representative_point()
    pct_val = row[col_name]
    label_str = f"{pct_val:.0f}" if col_name != "pct_OTHER" else f"{pct_val:.1f}"
    text_color = "white" if pct_val >= threshold else "#111111"
    ax.annotate(
        text=label_str,
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=5.5,
        fontweight="bold",
        color=text_color,
    )

  ax.set_title(title, fontsize=13, fontweight="bold", pad=8)
  ax.axis("off")

fig.suptitle(
    "North Carolina Voter Registration Share by Party and County (Status: A"
    " or I)",
    fontsize=16,
    fontweight="bold",
    y=0.98,
)

plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(output_img_path, dpi=250, bbox_inches="tight")
print(f"Saved multi-choropleth map to: {output_img_path}")
plt.show()
