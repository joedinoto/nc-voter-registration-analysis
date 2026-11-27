#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 12:02:01 2026

@author: linuxlaptop
"""

# packages
import polars as pl

# Source
# https://www.ncsbe.gov/results-data/voter-registration-data

# variables
source = "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/data/ncvoter_Statewide.txt"

# 1. Scan lazily and load ONLY the 3 required columns
lf = (
    pl.scan_csv(
        source, 
        separator="\t", 
        encoding="utf8-lossy", 
        ignore_errors=True
    )
    .select(["first_name", "last_name", "voter_reg_num"])
)

# 2. Build the aggregation lazily
top_100_query = (
    lf.filter(
        pl.col("first_name").is_not_null() & 
        pl.col("last_name").is_not_null()
    )
    .with_columns([
        pl.col("first_name").str.strip_chars().str.to_uppercase(),
        pl.col("last_name").str.strip_chars().str.to_uppercase()
    ])
    .filter(
        (pl.col("first_name") != "") & 
        (pl.col("last_name") != "")
    )
    .group_by(["first_name", "last_name"])
    .agg(
        pl.col("voter_reg_num").n_unique().alias("voter_count")
    )
    .sort("voter_count", descending=True)
    .head(100)
)

# 3. Execute using the streaming engine to keep RAM usage low
top_100_names = top_100_query.collect(engine="streaming")

print(top_100_names)
top_100_names.write_csv("top_100_names.csv")


