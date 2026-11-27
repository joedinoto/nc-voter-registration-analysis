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
dateformat = "%m/%d/%Y %I:%M:%S %p"
# read in the data
df = pl.read_csv(
    source,
    # columns = ['voter_reg_num', 'voter_status_desc', 
    #            'voter_status_reason_desc','party_cd',
    #            'gender_code', 'birth_year',
    #            'ethnic_code','race_code',
    #            'cong_dist_abbrv'],
    encoding="utf8-lossy",
    ignore_errors=True,
    separator="\t"
    #n_rows=100000
    ).sample(n=10000,seed=42)

df.write_csv("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files/10k_random_rows.csv")