#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:01:16 2026

@author: linuxlaptop
"""
from pathlib import Path
import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
shapefile_zip_path = Path(
    "/home/linuxlaptop/Documents/Python"
    " Experiments/Shapefile/cb_2025_us_all_500k.zip"
)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
output_dir.mkdir(parents=True, exist_ok=True)
output_img_path = img_dir / "nc_median_age_choropleth.png"

CURRENT_YEAR = 2026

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

# 3. Compute median voter age per county in Polars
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
    .sort(["county_id", "age"])
    .collect(engine="streaming")
)

median_df = (
    agg_df.with_columns([
        pl.col("voter_count").cum_sum().over("county_id").alias("cum_voters"),
        pl.col("voter_count").sum().over("county_id").alias("total_voters"),
    ])
    .filter(pl.col("cum_voters") >= pl.col("total_voters") * 0.50)
    .group_by(["county_id", "county_name", "fips"])
    .agg(pl.col("age").first().alias("median_age"))
    .sort("county_id")
)

import io
import zipfile

# 4. Automatically find and extract the county shapefile (handles nested zips)
extracted_dir = output_dir / "nc_shapefile_extracted"
extracted_dir.mkdir(parents=True, exist_ok=True)

with zipfile.ZipFile(shapefile_zip_path, "r") as outer_zip:
  names = outer_zip.namelist()
  print("Contents of outer zip:", names)

  # Case A: Inner zip file for counties exists (standard for Census _all_500k.zip)
  county_zips = [
      n for n in names if "county" in n.lower() and n.endswith(".zip")
  ]
  # Case B: Loose .shp files exist directly inside outer zip
  county_shps = [
      n for n in names if "county" in n.lower() and n.endswith(".shp")
  ]

  if county_zips:
    inner_bytes = outer_zip.read(county_zips[0])
    with zipfile.ZipFile(io.BytesIO(inner_bytes), "r") as inner_zip:
      inner_zip.extractall(extracted_dir)
  elif county_shps:
    outer_zip.extractall(extracted_dir)
  else:
    raise FileNotFoundError(
        f"Could not find a county layer inside {shapefile_zip_path}. Found:"
        f" {names}"
    )

# Locate the extracted .shp file and load it
shp_files = list(extracted_dir.glob("*county*.shp"))
gdf_all = gpd.read_file(shp_files[0])
gdf_nc = gdf_all[gdf_all["STATEFP"] == "37"].copy()
gdf_nc["fips"] = gdf_nc["GEOID"].astype(str)

# Reproject to NAD83 / North Carolina State Plane (EPSG:2264)
gdf_nc = gdf_nc.to_crs(epsg=2264)
map_df = gdf_nc.merge(median_df.to_pandas(), on="fips", how="left")


# 5. Plot Choropleth Map with Diverging Colorblind-Friendly Scale (Lighter = Younger)
fig, ax = plt.subplots(figsize=(16, 8))

# Colorblind-safe diverging scale anchored with pale cream/yellow on the younger end,
# transitioning through teal/blue into deep purple-indigo on the older end
young_to_old_cmap = mcolors.LinearSegmentedColormap.from_list(
    "young_light_diverging",
    [
        "#ffffd9",  # Youngest (very light cream-yellow)
        "#edf8b1",
        "#c7e9b4",
        "#7fcdbb",  # Midpoint (soft teal)
        "#41b6c4",
        "#1d91c0",
        "#225ea8",
        "#0c2c84",  # Oldest (deep navy)
    ],
)

map_df.plot(
    column="median_age",
    cmap=young_to_old_cmap,
    linewidth=0.6,
    edgecolor="#444444",
    legend=True,
    legend_kwds={
        "label": (
            f"Median Voter Age in {CURRENT_YEAR} (Years — Lighter = Younger)"
        ),
        "orientation": "horizontal",
        "shrink": 0.45,
        "pad": 0.04,
        "aspect": 30,
    },
    ax=ax,
)

# Label each county with its median age
for _, row in map_df.iterrows():
  pt = row["geometry"].representative_point()
  age_val = int(row["median_age"])
  text_color = (
      "white" if age_val >= map_df["median_age"].quantile(0.65) else "#111111"
  )
  ax.annotate(
      text=str(age_val),
      xy=(pt.x, pt.y),
      ha="center",
      va="center",
      fontsize=6.5,
      fontweight="bold",
      color=text_color,
  )

ax.set_title(
    f"North Carolina Median Voter Age by County ({CURRENT_YEAR}, Status: A"
    " or I)",
    fontsize=15,
    fontweight="bold",
    pad=12,
)
ax.axis("off")

plt.tight_layout()
plt.savefig(output_img_path, dpi=250, bbox_inches="tight")
print(f"Saved choropleth map to: {output_img_path}")
plt.show()
