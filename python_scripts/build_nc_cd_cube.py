#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 18:58:17 2026

@author: linuxlaptop
"""

from pathlib import Path
import polars as pl

# Project paths
BASE_DIR = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data")
RAW_FILE = BASE_DIR / "data" / "ncvoter_Statewide.txt"
OUTPUT_CUBE = BASE_DIR / "output" / "nc_cd_demographic_cube.parquet"
OUTPUT_SUMMARY_CSV = BASE_DIR / "csv files" / "nc_party_registration_by_cd.csv"

REFERENCE_YEAR = 2026


def build_cd_cube() -> None:
    OUTPUT_CUBE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_SUMMARY_CSV.parent.mkdir(parents=True, exist_ok=True)

    # Only read required columns to keep memory usage minimal
    cols_to_read = [
        "cong_dist_abbrv",
        "status_cd",
        "party_cd",
        "gender_code",
        "race_code",
        "birth_year",
    ]

    schema_overrides = {
        "cong_dist_abbrv": pl.Categorical,
        "status_cd": pl.Categorical,
        "party_cd": pl.Categorical,
        "gender_code": pl.Categorical,
        "race_code": pl.Categorical,
        "birth_year": pl.Int32,
    }

    # NCSBE statewide files are tab-delimited with Latin-1/Windows-1252 encoding
    lazy_df = (
        pl.scan_csv(
            RAW_FILE,
            separator="\t",
            encoding="utf8-lossy",
            schema_overrides=schema_overrides,
            ignore_errors=True,
        )
        .select(cols_to_read)
    )


    # Filter to Active/Inactive voters aged 18+ and normalize party/district labels
    cleaned = (
        lazy_df.filter(pl.col("status_cd").is_in(["A", "I"]))
        .with_columns((pl.lit(REFERENCE_YEAR) - pl.col("birth_year")).alias("age"))
        .filter((pl.col("age") >= 18) & (pl.col("age") <= 120))
        .with_columns(
            pl.when(pl.col("cong_dist_abbrv").is_null() | (pl.col("cong_dist_abbrv").cast(pl.Utf8).str.strip_chars() == ""))
            .then(pl.lit("UNASSIGNED"))
            .otherwise(pl.col("cong_dist_abbrv").cast(pl.Utf8).str.strip_chars())
            .alias("cong_dist_abbrv"),
            pl.when(pl.col("party_cd").cast(pl.Utf8).is_in(["DEM", "REP", "UNA"]))
            .then(pl.col("party_cd").cast(pl.Utf8))
            .otherwise(pl.lit("OTHER"))
            .alias("party_group"),
            pl.col("gender_code").cast(pl.Utf8).fill_null("U").replace("", "U").alias("gender_code"),
            pl.col("race_code").cast(pl.Utf8).fill_null("U").replace("", "U").alias("race_code"),
        )
    )

    # Aggregate into a compact demographic cube
    cube = (
        cleaned.group_by(
            [
                "cong_dist_abbrv",
                "status_cd",
                "birth_year",
                "age",
                "gender_code",
                "race_code",
                "party_group",
            ]
        )
        .agg(pl.len().alias("voter_count"))
        .collect(engine="streaming")
    )

    cube.write_parquet(OUTPUT_CUBE)
    print(f"Saved cube with {cube.height:,} rows to: {OUTPUT_CUBE}")

    # Export a quick Congressional District x Party summary CSV (matching your county CSV format)
    cd_summary = (
        cube.group_by(["cong_dist_abbrv", "party_group"])
        .agg(pl.col("voter_count").sum())
        .pivot(on="party_group", index="cong_dist_abbrv", values="voter_count")
        .fill_null(0)
    )

    for col in ["DEM", "REP", "UNA", "OTHER"]:
        if col not in cd_summary.columns:
            cd_summary = cd_summary.with_columns(pl.lit(0).alias(col))

    cd_summary = (
        cd_summary.with_columns(
            (pl.col("DEM") + pl.col("REP") + pl.col("UNA") + pl.col("OTHER")).alias("total_voters")
        )
        .with_columns(
            (pl.col("DEM") / pl.col("total_voters") * 100).round(2).alias("pct_DEM"),
            (pl.col("REP") / pl.col("total_voters") * 100).round(2).alias("pct_REP"),
            (pl.col("UNA") / pl.col("total_voters") * 100).round(2).alias("pct_UNA"),
            (pl.col("OTHER") / pl.col("total_voters") * 100).round(2).alias("pct_OTHER"),
        )
        .sort("cong_dist_abbrv")
    )

    cd_summary.write_csv(OUTPUT_SUMMARY_CSV)
    print(f"Saved summary CSV to: {OUTPUT_SUMMARY_CSV}")
    print(cd_summary)


if __name__ == "__main__":
    build_cd_cube()
