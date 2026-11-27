#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 11:00:56 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extracts and aggregates Active/Inactive North Carolina voters from the raw
8M-row file into a compact demographic cube (birth_year, gender_code,
race_code, party_cd) for instant downstream plotting and statistical analysis.
"""

from pathlib import Path
import polars as pl

# 1. File paths
source_path = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election"
    " Data/data/ncvoter_Statewide.txt"
)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
output_dir.mkdir(parents=True, exist_ok=True)

demo_cube_path = output_dir / "nc_demographic_cube.parquet"

# 2. Scan raw file with Categorical overrides to keep RAM usage minimal
REFERENCE_YEAR = 2026

schema_overrides = {
    "status_cd": pl.Categorical,
    "race_code": pl.Categorical,
    "party_cd": pl.Categorical,
    "gender_code": pl.Categorical,
    "birth_year": pl.Int32,
}

demo_cube = (
    pl.scan_csv(
        source_path,
        separator="\t",
        quote_char='"',
        ignore_errors=True,
        encoding="utf8-lossy",
        schema_overrides=schema_overrides,
    )
    .select(["status_cd", "race_code", "party_cd", "gender_code", "birth_year"])
    .filter(pl.col("status_cd").is_in(["A", "I"]))
    .with_columns([
        # Group minor parties into OTHER to match your previous charts
        pl.when(pl.col("party_cd").is_in(["DEM", "REP", "UNA"]))
        .then(pl.col("party_cd").cast(pl.String))
        .otherwise(pl.lit("OTHER"))
        .alias("party_group"),
        # Clean missing/blank codes
        pl.col("race_code").cast(pl.String).fill_null("U").replace("", "U"),
        pl.col("gender_code").cast(pl.String).fill_null("U").replace("", "U"),
        # Compute age in 2026
        (pl.lit(REFERENCE_YEAR) - pl.col("birth_year")).alias("age"),
    ])
    .group_by(["birth_year", "age", "gender_code", "race_code", "party_group"])
    .agg(pl.len().alias("voter_count"))
    .sort(["birth_year", "gender_code", "race_code", "party_group"])
    .collect(engine="streaming")
)

# 3. Save compact Parquet cube and print quick sanity checks
demo_cube.write_parquet(demo_cube_path)
print(f"Saved demographic cube ({len(demo_cube):,} rows) to: {demo_cube_path}")
print(f"Total Active + Inactive voters captured: {demo_cube['voter_count'].sum():,}\n")

print("=== Voters by Party Group ===")
print(
    demo_cube.group_by("party_group")
    .agg(pl.col("voter_count").sum())
    .sort("voter_count", descending=True)
)

print("\n=== Voters by Sex (gender_code) ===")
print(
    demo_cube.group_by("gender_code")
    .agg(pl.col("voter_count").sum())
    .sort("voter_count", descending=True)
)

print("\n=== Voters by Race (race_code) ===")
print(
    demo_cube.group_by("race_code")
    .agg(pl.col("voter_count").sum())
    .sort("voter_count", descending=True)
)
