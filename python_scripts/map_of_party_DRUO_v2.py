#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:21:48 2026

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
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
output_dir.mkdir(parents=True, exist_ok=True)

nc_geo_cache = output_dir / "nc_counties_2264.parquet"
output_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_party_choropleth_grid.png"

shapefile_zip_path = Path(
    "/home/linuxlaptop/Documents/Python"
    " ExperimentsShapefile/cb_2025_us_all_500k.zip"
)
extracted_dir = output_dir / "nc_shapefile_extracted"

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

# 3 & 4. Single-pass lazy aggregation (replaces group_by + pivot)
party_exprs = [
    pl.len().alias("total_voters"),
    (pl.col("party_cd") == "DEM").sum().alias("DEM"),
    (pl.col("party_cd") == "REP").sum().alias("REP"),
    (pl.col("party_cd") == "UNA").sum().alias("UNA"),
    (~pl.col("party_cd").is_in(["DEM", "REP", "UNA"])).sum().alias("OTHER"),
]

party_wide = (
    pl.scan_csv(
        source_path,
        separator="\t",
        quote_char='"',
        ignore_errors=True,
        encoding="utf8-lossy",
        schema_overrides={"party_cd": pl.Categorical, "status_cd": pl.Categorical},
    )
    .select(["county_id", "party_cd", "status_cd"])
    .filter(pl.col("status_cd").is_in(["A", "I"]))
    .group_by("county_id")
    .agg(party_exprs)
    .join(county_lookup, on="county_id", how="right")
    .fill_null(0)
    .with_columns([
        (pl.col(p) / pl.col("total_voters") * 100)
        .round(2)
        .fill_nan(0.0)
        .alias(f"pct_{p}")
        for p in ["DEM", "REP", "UNA", "OTHER"]
    ])
    .sort("county_id")
    .collect(engine="streaming")
)

party_wide.write_csv(output_csv_path)
print(f"Saved county party percentages to: {output_csv_path}")

# 5. Load NC County boundaries and cache as projected GeoParquet
if not nc_geo_cache.exists():
    shp_files = list(extracted_dir.glob("*county*.shp"))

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
    gdf_nc = gdf_nc.to_crs(epsg=2264)
    gdf_nc.to_parquet(nc_geo_cache)
else:
    gdf_nc = gpd.read_parquet(nc_geo_cache)

map_df = gdf_nc.merge(party_wide.to_pandas(), on="fips", how="left")
map_df["label_pt"] = map_df.geometry.representative_point()

# 6. Reusable 2x2 Plotting Function
def plot_choropleth_grid(gdf, panels, suptitle, save_path):
    fig, axes = plt.subplots(2, 2, figsize=(22, 11), layout="constrained")

    for ax, (col_name, title, cmap_name, fmt) in zip(axes.flat, panels):
        vmin, vmax = gdf[col_name].min(), gdf[col_name].max()
        threshold = vmin + (vmax - vmin) * 0.62

        gdf.plot(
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

        for pt, val in zip(gdf["label_pt"], gdf[col_name]):
            ax.annotate(
                text=f"{val:{fmt}}",
                xy=(pt.x, pt.y),
                ha="center",
                va="center",
                fontsize=5.5,
                fontweight="bold",
                color="white" if val >= threshold else "#111111",
            )

        ax.set_title(title, fontsize=13, fontweight="bold", pad=8)
        ax.axis("off")

    fig.suptitle(suptitle, fontsize=16, fontweight="bold")
    plt.savefig(save_path, dpi=250, bbox_inches="tight")
    print(f"Saved multi-choropleth map to: {save_path}")
    plt.show()


panels = [
    ("pct_DEM", "Democratic (DEM)", "Blues", ".0f"),
    ("pct_REP", "Republican (REP)", "Reds", ".0f"),
    ("pct_UNA", "Unaffiliated (UNA)", "Purples", ".0f"),
    ("pct_OTHER", "Minor / Other Parties (LIB, GRE, CST, etc.)", "YlGn", ".1f"),
]

plot_choropleth_grid(
    map_df,
    panels,
    "North Carolina Voter Registration Share by Party and County (Status: A or I)",
    output_img_path,
)
