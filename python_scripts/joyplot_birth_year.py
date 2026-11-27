#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 12:37:57 2026

@author: linuxlaptop
"""
from pathlib import Path
import matplotlib.cm as cm
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

# 1. Define file paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
output_csv_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/output/joyplot.csv"
)
output_img_path = output_csv_path.with_suffix(".png")
output_csv_path.parent.mkdir(parents=True, exist_ok=True)

# 2. Official NCSBE County ID (1-100) to County Name mapping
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

# 3. Scan, filter, aggregate, and join county names lazily
lazy_query = (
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
    .group_by(["county_id", "birth_year"])
    .agg(pl.len().alias("voter_count"))
    .join(county_lookup, on="county_id", how="left")
    .select(["county_id", "county_name", "birth_year", "voter_count"])
    .sort(["county_id", "birth_year"])
)

# 4. Execute using streaming engine and save CSV
agg_df = lazy_query.collect(engine="streaming")
agg_df.write_csv(output_csv_path)
print(f"Saved aggregated data ({len(agg_df)} rows) to: {output_csv_path}")

# 5. Pivot with county_name as columns (preserving A-Z county_id order)
pdf = agg_df.to_pandas()
pivoted = pdf.pivot(
    index="birth_year", columns="county_name", values="voter_count"
).fillna(0)

ordered_cols = [c for c in NC_COUNTIES if c in pivoted.columns]
pivoted = pivoted[ordered_cols]

# 6. Pure Matplotlib Ridgeline / Joyplot (No joypy required)
years = pivoted.index.to_numpy()
counties = pivoted.columns.tolist()
num_counties = len(counties)

fig, ax = plt.subplots(figsize=(12, 26))
colors = cm.viridis(np.linspace(0, 1, num_counties))
overlap = 1.8

for idx, county in enumerate(counties):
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
ax.set_yticklabels(list(reversed(counties)), fontsize=8.5)
ax.set_ylim(-0.5, num_counties + 1)

ax.set_xlabel("Birth Year", fontsize=12)
ax.set_title(
    "NC Voter Birth Year Distribution by County (Status: A or I)",
    fontsize=14,
    pad=15,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", linestyle="--", alpha=0.4)

plt.tight_layout()
plt.savefig(output_img_path, dpi=200, bbox_inches="tight")
print(f"Saved joyplot image to: {output_img_path}")
plt.show()
