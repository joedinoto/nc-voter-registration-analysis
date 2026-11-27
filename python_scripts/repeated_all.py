#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 10:14:06 2026

@author: linuxlaptop
"""

import polars as pl

source = "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/data/ncvoter_Statewide.txt"
repeated = "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files/repeated_voters.csv"
output = "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files/repeated_all_fields.csv"

# 1. Scan the repeated voter IDs lazily
repeated_lazy = pl.scan_csv(
    repeated,
    schema_overrides={"voter_reg_num": pl.String}
)

# 2. Stream the join directly to disk (uses minimal RAM)
(
    pl.scan_csv(
        source,
        schema_overrides={"voter_reg_num": pl.String},
        encoding="utf8-lossy",
        ignore_errors=True,
        separator="\t",
        low_memory=True  # Reduces memory footprint during parsing
    )
    .join(repeated_lazy, on="voter_reg_num", how="semi")
    .sink_csv(output)
)

# 3. Verify the output by lazily reading just the top rows and count
result = pl.scan_csv(output)
print("Total rows:", result.select(pl.len()).collect().item())
print(result.head().collect())
