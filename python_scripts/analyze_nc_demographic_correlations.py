#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 19:08:14 2026

@author: linuxlaptop
"""

from pathlib import Path
import numpy as np
import polars as pl
import matplotlib.pyplot as plt

BASE_DIR = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data")
CUBE_PATH = BASE_DIR / "output" / "nc_cd_demographic_cube.parquet"
OUTPUT_CSV = BASE_DIR / "csv files" / "nc_demographic_party_correlations.csv"
OUTPUT_IMG = BASE_DIR / "output_images" / "nc_demographic_party_correlation_heatmap.png"


def weighted_corr_matrix(X: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Compute exact voter-weighted Pearson correlation matrix."""
    w = weights / weights.sum()
    mean = np.average(X, axis=0, weights=w)
    centered = X - mean
    cov = (centered * w[:, None]).T @ centered
    std = np.sqrt(np.diag(cov))
    # Avoid division by zero for constant columns
    denom = np.outer(std, std)
    corr = np.divide(cov, denom, out=np.zeros_like(cov), where=denom > 0)
    np.fill_diagonal(corr, 1.0)
    return corr


def weighted_cramers_v(df: pl.DataFrame, feature_col: str, target_col: str = "party_group") -> float:
    """Compute voter-weighted Cramér's V (0 = no association, 1 = perfect association)."""
    ct = (
        df.group_by([feature_col, target_col])
        .agg(pl.col("voter_count").sum())
        .pivot(on=target_col, index=feature_col, values="voter_count")
        .fill_null(0)
    )
    observed = ct.drop(feature_col).to_numpy().astype(float)
    n = observed.sum()
    row_sums = observed.sum(axis=1, keepdims=True)
    col_sums = observed.sum(axis=0, keepdims=True)
    expected = (row_sums @ col_sums) / n
    chi2 = np.nansum((observed - expected) ** 2 / np.where(expected > 0, expected, np.nan))
    r, k = observed.shape
    return float(np.sqrt(chi2 / (n * min(r - 1, k - 1))))


def run_correlation_analysis() -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_IMG.parent.mkdir(parents=True, exist_ok=True)

    df = pl.read_parquet(CUBE_PATH).with_columns(
        pl.when(pl.col("age") < 30).then(pl.lit("18-29"))
        .when(pl.col("age") < 45).then(pl.lit("30-44"))
        .when(pl.col("age") < 65).then(pl.lit("45-64"))
        .otherwise(pl.lit("65+"))
        .alias("age_bracket"),
    ).with_columns(
        (pl.col("race_code") + "_" + pl.col("gender_code")).alias("race_x_gender"),
        (pl.col("race_code") + "_" + pl.col("gender_code") + "_" + pl.col("age_bracket")).alias("race_x_gender_x_age"),
    )

    # 1. Overall Categorical Association Strength (Cramér's V)
    print("\n=== OVERALL ASSOCIATION WITH PARTY (WEIGHTED CRAMÉR'S V) ===")
    for col_name, label in [
        ("race_code", "Race alone"),
        ("gender_code", "Gender alone"),
        ("age_bracket", "Age Bracket alone"),
        ("race_x_gender", "Race × Gender"),
        ("race_x_gender_x_age", "Race × Gender × Age Bracket"),
    ]:
        v = weighted_cramers_v(df, col_name)
        print(f"{label:<30}: V = {v:.4f}")

    # 2. Build Numeric & One-Hot Matrix for Weighted Pearson Correlation (r)
    encoded = df.with_columns(
        # Party targets
        (pl.col("party_group") == "DEM").cast(pl.Float64).alias("Party: DEM"),
        (pl.col("party_group") == "REP").cast(pl.Float64).alias("Party: REP"),
        (pl.col("party_group") == "UNA").cast(pl.Float64).alias("Party: UNA"),
        (pl.col("party_group") == "OTHER").cast(pl.Float64).alias("Party: OTHER"),
        # Continuous Age & Age Brackets
        pl.col("age").cast(pl.Float64).alias("Age (Continuous)"),
        (pl.col("age") < 30).cast(pl.Float64).alias("Age: 18–29"),
        (pl.col("age") >= 65).cast(pl.Float64).alias("Age: 65+"),
        # Gender
        (pl.col("gender_code") == "F").cast(pl.Float64).alias("Gender: Female"),
        (pl.col("gender_code") == "M").cast(pl.Float64).alias("Gender: Male"),
        # Major Races
        (pl.col("race_code") == "W").cast(pl.Float64).alias("Race: White"),
        (pl.col("race_code") == "B").cast(pl.Float64).alias("Race: Black"),
        (pl.col("race_code") == "A").cast(pl.Float64).alias("Race: Asian"),
        (pl.col("race_code") == "I").cast(pl.Float64).alias("Race: Native Amer."),
        # Key Race × Gender Combinations
        ((pl.col("race_code") == "B") & (pl.col("gender_code") == "F")).cast(pl.Float64).alias("Combo: Black Female"),
        ((pl.col("race_code") == "B") & (pl.col("gender_code") == "M")).cast(pl.Float64).alias("Combo: Black Male"),
        ((pl.col("race_code") == "W") & (pl.col("gender_code") == "M")).cast(pl.Float64).alias("Combo: White Male"),
        ((pl.col("race_code") == "W") & (pl.col("gender_code") == "F")).cast(pl.Float64).alias("Combo: White Female"),
        # Key Race × Age Combinations
        ((pl.col("race_code") == "W") & (pl.col("age") >= 65)).cast(pl.Float64).alias("Combo: White 65+"),
        ((pl.col("race_code") == "W") & (pl.col("age") < 30)).cast(pl.Float64).alias("Combo: White 18–29"),
        ((pl.col("race_code") == "B") & (pl.col("age") >= 65)).cast(pl.Float64).alias("Combo: Black 65+"),
    )

    feature_cols = [
        "Age (Continuous)",
        "Age: 18–29",
        "Age: 65+",
        "Gender: Female",
        "Gender: Male",
        "Race: White",
        "Race: Black",
        "Race: Asian",
        "Race: Native Amer.",
        "Combo: Black Female",
        "Combo: Black Male",
        "Combo: White Male",
        "Combo: White Female",
        "Combo: White 65+",
        "Combo: White 18–29",
        "Combo: Black 65+",
    ]
    party_cols = ["Party: DEM", "Party: REP", "Party: UNA", "Party: OTHER"]
    all_cols = party_cols + feature_cols

    X = encoded.select(all_cols).to_numpy()
    weights = encoded["voter_count"].to_numpy().astype(float)

    corr_full = weighted_corr_matrix(X, weights)

    # Save full correlation matrix to CSV
    corr_df = pl.DataFrame(corr_full, schema=all_cols).with_columns(
        pl.Series("Variable", all_cols)
    ).select(["Variable"] + all_cols)
    corr_df.write_csv(OUTPUT_CSV)
    print(f"\nSaved full correlation matrix CSV to: {OUTPUT_CSV}")

    # Extract Feature vs. Party sub-matrix for clean visual heatmap
    sub_corr = corr_full[len(party_cols):, :len(party_cols)]

    # Print ranked strongest correlations per party
    print("\n=== STRONGEST CORRELATIONS (PEARSON r) BY PARTY ===")
    for j, p_name in enumerate(party_cols):
        order = np.argsort(np.abs(sub_corr[:, j]))[::-1]
        top_items = [f"{feature_cols[idx]} ({sub_corr[idx, j]:+.3f})" for idx in order[:4]]
        print(f"{p_name:<14}: " + " | ".join(top_items))

    # Plot 300-DPI Annotated Heatmap
    fig, ax = plt.subplots(figsize=(10, 9.5), dpi=300)
    fig.patch.set_facecolor("white")

    vmax = np.max(np.abs(sub_corr))
    im = ax.imshow(sub_corr, cmap="RdBu", vmin=-vmax, vmax=vmax, aspect="auto")

    ax.set_xticks(np.arange(len(party_cols)))
    ax.set_xticklabels(["DEM", "REP", "UNA", "OTHER"], fontsize=11, fontweight="bold")
    ax.xaxis.tick_top()

    ax.set_yticks(np.arange(len(feature_cols)))
    ax.set_yticklabels(feature_cols, fontsize=10, fontweight="bold")

    # Annotate every cell with its exact r value
    for i in range(len(feature_cols)):
        for j in range(len(party_cols)):
            val = sub_corr[i, j]
            text_color = "white" if abs(val) > vmax * 0.55 else "#111111"
            ax.text(j, i, f"{val:+.3f}", ha="center", va="center", color=text_color, fontsize=9.5, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.04)
    cbar.set_label("Voter-Weighted Pearson Correlation (r)", fontsize=10, fontweight="bold")

    ax.set_title(
        "NC Voter Registration: Demographic & Combination Correlations with Party (2026)",
        fontsize=12.5,
        fontweight="bold",
        pad=28,
    )
    plt.tight_layout()
    plt.savefig(OUTPUT_IMG, dpi=300)
    plt.close()
    print(f"Saved heatmap to: {OUTPUT_IMG}")


if __name__ == "__main__":
    run_correlation_analysis()
