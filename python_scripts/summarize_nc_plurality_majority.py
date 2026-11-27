#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2x3 Summary Table of North Carolina Registered Voters (DEM, REP, UNA)
in Majority (>=50%) vs. Plurality (<50%) Counties.
"""

from pathlib import Path
import pandas as pd

# 1. File paths (reusing cached CSV from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
summary_csv_path = csv_dir / "nc_plurality_majority_summary_2x3.csv"

# 2. Load county-level registration data
df = pd.read_csv(party_csv_path)

# 3. Classify each county by leading group (DEM, REP, UNA) and Majority vs. Plurality
pct_cols = ["pct_DEM", "pct_REP", "pct_UNA"]
df["leader"] = df[pct_cols].idxmax(axis=1).str.replace("pct_", "", regex=False)
df["top_pct"] = df[pct_cols].max(axis=1)
df["tier"] = df["top_pct"].apply(
    lambda x: "Majority (≥50%)" if x >= 50.0 else "Plurality (<50%)"
)

# Extract the winning group's own voter count in each county
# (e.g., DEM voters in a DEM-led county, REP voters in a REP-led county)
df["leader_voters"] = df.apply(lambda row: row[row["leader"]], axis=1)

# 4. Build the 2x3 Pivot Table of Voter Sums
tier_order = ["Majority (≥50%)", "Plurality (<50%)"]
party_order = ["DEM", "REP", "UNA"]

voter_table = (
    df.pivot_table(
        index="tier",
        columns="leader",
        values="leader_voters",
        aggfunc="sum",
        fill_value=0,
    )
    .reindex(index=tier_order, columns=party_order, fill_value=0)
)

# Add Row and Column Totals
voter_table["Row Total"] = voter_table.sum(axis=1)
voter_table.loc["Column Total"] = voter_table.sum(axis=0)

# 5. Also build a matching 2x3 County Count table for quick context
county_table = (
    df.pivot_table(
        index="tier",
        columns="leader",
        values="county_id",
        aggfunc="count",
        fill_value=0,
    )
    .reindex(index=tier_order, columns=party_order, fill_value=0)
)
county_table["Row Total"] = county_table.sum(axis=1)
county_table.loc["Column Total"] = county_table.sum(axis=0)

# 6. Print formatted tables to console and export to CSV
print("\n=== REGISTERED VOTERS OF LEADING GROUP BY COUNTY TIER (2x3) ===")
print(voter_table.map(lambda x: f"{int(x):,}"))

print("\n=== NUMBER OF COUNTIES BY LEADING GROUP & TIER (2x3) ===")
print(county_table.map(lambda x: f"{int(x):,}"))

voter_table.to_csv(summary_csv_path)
print(f"\nSaved 2x3 summary table to: {summary_csv_path}")
