#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 12:02:01 2026

@author: linuxlaptop
"""

# packages
import polars as pl

# variables
source = "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/data/ncvoter_Statewide.txt"

# read in the data as a string
df_voter_reg_num = pl.read_csv(
    source,
    columns=['voter_reg_num'],
    schema_overrides={'voter_reg_num': pl.String},
    encoding="utf8-lossy",
    ignore_errors=True,
    separator="\t"
)


# filter out empty entries, count appearances, and keep counts > 1
repeated_voters = (
    df_voter_reg_num.filter(
        pl.col('voter_reg_num').is_not_null() &
        (pl.col('voter_reg_num').str.strip_chars() != "")
    )
    .group_by('voter_reg_num')
    .agg(pl.len().alias('count'))
    .filter(pl.col('count') > 1)
    .sort('count', descending=True)
)

repeated_voters.write_csv("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files/repeated_voters.csv")