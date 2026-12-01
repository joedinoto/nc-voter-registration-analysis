#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:46:46 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import math
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache_html_voter_reg"
CSV_DIR = BASE_DIR / "output_csv"
PNG_DIR = BASE_DIR / "output_png"

for folder in (CSV_DIR, PNG_DIR):
    folder.mkdir(parents=True, exist_ok=True)

CSV_OUTPUT = CSV_DIR / "nc_county_hispanic_percentages.csv"
PLOT_OUTPUT = PNG_DIR / "nc_counties_ethnicity_hispanic.png"


def extract_kendo_data(html_text: str) -> pd.DataFrame | None:
    """Extracts the embedded Kendo Grid JSON array ('Data':[...]) from cached HTML."""
    marker = '"Data":['
    start_idx = html_text.find(marker)
    if start_idx == -1:
        return None

    decoder = json.JSONDecoder()
    records, _ = decoder.raw_decode(html_text, start_idx + len('"Data":'))
    if not records:
        return None

    return pd.DataFrame(records)


def main():
    cache_files = sorted(CACHE_DIR.glob("*.html"))
    if not cache_files:
        print(f"No cached HTML files found in '{CACHE_DIR}'.")
        return

    print(f"Parsing {len(cache_files)} cached snapshots for county-level Hispanic ethnicity data...")

    all_rows = []

    for filepath in cache_files:
        date_str = filepath.stem
        dt = pd.to_datetime(date_str, format="%Y-%m-%d", errors="coerce")
        if pd.isna(dt):
            continue

        html_text = filepath.read_text(encoding="utf-8")
        df = extract_kendo_data(html_text)
        if df is None or df.empty or "CountyName" not in df.columns or "Total" not in df.columns:
            continue

        # Normalize county names and exclude Statewide Total
        df["CountyName"] = df["CountyName"].astype(str).str.strip().str.upper()
        df = df[~df["CountyName"].str.contains("TOTAL")]

        totals = pd.to_numeric(df["Total"], errors="coerce")
        valid_mask = totals > 0
        df = df[valid_mask].copy()
        totals = totals[valid_mask]

        if "Hispanic" in df.columns:
            counts = pd.to_numeric(df["Hispanic"], errors="coerce").fillna(0)
            hispanic_pct = (counts.values / totals.values) * 100.0
        else:
            hispanic_pct = 0.0

        snapshot = pd.DataFrame({
            "Date": dt,
            "County": df["CountyName"].values,
            "Hispanic": hispanic_pct,
        })

        all_rows.append(snapshot)

    if not all_rows:
        print("No valid county records were extracted.")
        return

    full_df = pd.concat(all_rows, ignore_index=True)
    full_df.to_csv(CSV_OUTPUT, index=False)
    print(f"Saved county-level Hispanic dataset to {CSV_OUTPUT} ({len(full_df):,} rows).")

    pivot_df = full_df.pivot_table(index="Date", columns="County", values="Hispanic")
    county_count = pivot_df.shape[1]

    fig, ax = plt.subplots(figsize=(14, 8))

    # Plot all 100 counties as semi-transparent lines
    for county in pivot_df.columns:
        ax.plot(
            pivot_df.index,
            pivot_df[county],
            color="#d62728",
            alpha=0.22,
            linewidth=1.0,
        )

    # Overlay the unweighted county median
    median_series = pivot_df.median(axis=1)
    ax.plot(
        pivot_df.index,
        median_series,
        color="black",
        linewidth=2.4,
        label="County Median",
    )

    # Highlight the highest and lowest counties on the most recent snapshot
    latest_date = pivot_df.index.max()
    latest_vals = pivot_df.loc[latest_date].dropna()
    if not latest_vals.empty:
        top_county = latest_vals.idxmax()
        bot_county = latest_vals.idxmin()

        ax.plot(
            pivot_df.index,
            pivot_df[top_county],
            color="#111111",
            linestyle="--",
            linewidth=1.4,
            label=f"Highest Latest: {top_county.title()} ({latest_vals[top_county]:.2f}%)",
        )
        ax.plot(
            pivot_df.index,
            pivot_df[bot_county],
            color="#555555",
            linestyle=":",
            linewidth=1.4,
            label=f"Lowest Latest: {bot_county.title()} ({latest_vals[bot_county]:.2f}%)",
        )

    # Scale y-axis cleanly to the maximum county share
    max_val = pivot_df.max().max()
    y_max = math.ceil(max_val / 2.0) * 2 if pd.notna(max_val) and max_val > 0 else 15

    ax.set_title(
        f"North Carolina Hispanic / Latino Voter Registration Share by County (2004–2026)\n({county_count} Counties)",
        fontsize=14,
        fontweight="bold",
    )
    ax.set_xlabel("Date", fontsize=11)
    ax.set_ylabel("Hispanic / Latino Share of Registered Voters (%)", fontsize=11)
    ax.set_ylim(0, y_max)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(loc="upper left", frameon=True)

    plt.tight_layout()
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved {PLOT_OUTPUT} (y-axis max: {y_max}%)")
    plt.close(fig)


if __name__ == "__main__":
    main()
