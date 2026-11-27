#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 12:46:01 2026

@author: linuxlaptop
"""

from pathlib import Path
import matplotlib.cm as cm
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
output_csv_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/output/joyplot.csv"
)
output_img_path = output_csv_path.with_name("joyplot_by_median_age.png")
output_csv_path.parent.mkdir(parents=True, exist_ok=True)

CURRENT_YEAR = 2026

# 2. NC County ID (1-100) to County Name lookup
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
})

# 3. Scan, filter, aggregate, and join county names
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
        & pl.col("birth_year").is_between(1900, 2026)
    )
    .group_by(["county_id", "birth_year"])
    .agg(pl.len().alias("voter_count"))
    .join(county_lookup, on="county_id", how="left")
    .select(["county_id", "county_name", "birth_year", "voter_count"])
    .sort(["county_id", "birth_year"])
    .collect(engine="streaming")
)

# 4. Calculate exact weighted median birth year & age for each county
median_stats = (
    agg_df.sort(["county_name", "birth_year"])
    .with_columns([
        pl.col("voter_count")
        .cum_sum()
        .over("county_name")
        .alias("cum_voters"),
        pl.col("voter_count").sum().over("county_name").alias("total_voters"),
    ])
    .filter(pl.col("cum_voters") >= (pl.col("total_voters") / 2.0))
    .group_by("county_name")
    .agg(pl.col("birth_year").first().alias("median_birth_year"))
    .with_columns((CURRENT_YEAR - pl.col("median_birth_year")).alias("median_age"))
    # Sort descending by median_birth_year = youngest median age at the top, oldest at bottom
    .sort(["median_birth_year", "county_name"], descending=[True, False])
)

# Save updated CSV including each county's median age
agg_with_medians = agg_df.join(
    median_stats, on="county_name", how="left"
).sort(["median_age", "county_name", "birth_year"])
agg_with_medians.write_csv(output_csv_path)
print(f"Saved aggregated data ({len(agg_with_medians):,} rows) to: {output_csv_path}")

# 5. Pivot and order columns from youngest median age to oldest median age
pdf = agg_df.to_pandas()
pivoted = pdf.pivot(
    index="birth_year", columns="county_name", values="voter_count"
).fillna(0)

ordered_counties = median_stats["county_name"].to_list()
median_ages = median_stats["median_age"].to_list()
pivoted = pivoted[ordered_counties]

# Create Y-axis labels showing "County Name (Median Age)"
y_labels = [
    f"{county} ({age})" for county, age in zip(ordered_counties, median_ages)
]

# 6. Pure Matplotlib Ridgeline Plot
years = pivoted.index.to_numpy()
num_counties = len(ordered_counties)

fig, ax = plt.subplots(figsize=(12, 26))
# Plasma or Viridis maps smoothly from young (top) to old (bottom)
colors = cm.plasma(np.linspace(0.1, 0.9, num_counties))
overlap = 1.8

for idx, county in enumerate(ordered_counties):
    y_base = num_counties - 1 - idx
    counts = pivoted[county].to_numpy()
    max_val = counts.max()
    heights = (counts / max_val) * overlap if max_val > 0 else counts

    ax.fill_between(
        years,
        y_base,
        y_base + heights,
        color=colors[idx],
        alpha=0.85,
        zorder=idx + 1,
    )
    ax.plot(
        years, y_base + heights, color="white", linewidth=0.7, zorder=idx + 1.5
    )
    ax.plot(
        years, y_base + heights, color="#222222", linewidth=0.3, zorder=idx + 1.6
    )

ax.set_yticks(range(num_counties))
ax.set_yticklabels(list(reversed(y_labels)), fontsize=8.5)
ax.set_ylim(-0.5, num_counties + 1)
ax.set_xlabel("Birth Year", fontsize=12)
ax.set_title(
    "NC Voter Birth Year Distribution by County — Sorted by Median Age"
    f" ({CURRENT_YEAR})",
    fontsize=14,
    pad=15,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", linestyle="--", alpha=0.4)

plt.tight_layout()
plt.savefig(output_img_path, dpi=200, bbox_inches="tight")
print(f"Saved sorted joyplot image to: {output_img_path}")
plt.show()
