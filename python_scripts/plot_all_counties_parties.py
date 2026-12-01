#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:51:12 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.lines import Line2D

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache_html_voter_reg"
CSV_DIR = BASE_DIR / "output_csv"
PNG_DIR = BASE_DIR / "output_png"

PNG_DIR.mkdir(parents=True, exist_ok=True)
PLOT_OUTPUT = PNG_DIR / "nc_all_counties_parties_combined.png"
CACHED_CSV = CSV_DIR / "nc_county_party_percentages.csv"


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


def load_county_party_data() -> pd.DataFrame:
    """Loads pre-parsed county party CSV if present, otherwise parses cached HTML."""
    if CACHED_CSV.exists():
        print(f"Loading pre-parsed county party data from {CACHED_CSV}...")
        df = pd.read_csv(CACHED_CSV)
        df["Date"] = pd.to_datetime(df["Date"])
        return df

    cache_files = sorted(CACHE_DIR.glob("*.html"))
    if not cache_files:
        raise FileNotFoundError(f"No cached HTML files found in '{CACHE_DIR}'.")

    print(f"Parsing {len(cache_files)} cached snapshots...")
    all_rows = []
    parties = {
        "Democratic": "Democrats",
        "Republican": "Republicans",
        "Unaffiliated": "Unaffiliated",
    }

    for filepath in cache_files:
        dt = pd.to_datetime(filepath.stem, format="%Y-%m-%d", errors="coerce")
        if pd.isna(dt):
            continue

        df = extract_kendo_data(filepath.read_text(encoding="utf-8"))
        if df is None or df.empty or "CountyName" not in df.columns or "Total" not in df.columns:
            continue

        df["CountyName"] = df["CountyName"].astype(str).str.strip().str.upper()
        df = df[~df["CountyName"].str.contains("TOTAL")]

        totals = pd.to_numeric(df["Total"], errors="coerce")
        valid_mask = totals > 0
        df = df[valid_mask].copy()
        totals = totals[valid_mask]

        snapshot = pd.DataFrame({
            "Date": dt,
            "County": df["CountyName"].values,
        })

        for label, json_key in parties.items():
            if json_key in df.columns:
                counts = pd.to_numeric(df[json_key], errors="coerce").fillna(0)
                snapshot[label] = (counts.values / totals.values) * 100.0
            else:
                snapshot[label] = 0.0

        all_rows.append(snapshot)

    return pd.concat(all_rows, ignore_index=True)


def main():
    full_df = load_county_party_data()

    party_styles = [
        ("Democratic", "#1f77b4"),
        ("Republican", "#d62728"),
        ("Unaffiliated", "#2ca02c"),
    ]

    fig, ax = plt.subplots(figsize=(16, 9))
    legend_handles = []
    total_lines = 0

    for party, color in party_styles:
        pivot_df = full_df.pivot_table(index="Date", columns="County", values=party)
        total_lines += pivot_df.shape[1]

        # Plot all 100 county lines with low opacity so overlapping bands show density
        for county in pivot_df.columns:
            ax.plot(
                pivot_df.index,
                pivot_df[county],
                color=color,
                alpha=0.11,
                linewidth=0.85,
            )

        # Overlay bold 100-county median trajectory
        median_series = pivot_df.median(axis=1)
        ax.plot(
            pivot_df.index,
            median_series,
            color=color,
            alpha=1.0,
            linewidth=2.6,
        )

        # Also plot the 25th–75th percentile interquartile shading for extra clarity
        q25 = pivot_df.quantile(0.25, axis=1)
        q75 = pivot_df.quantile(0.75, axis=1)
        ax.fill_between(pivot_df.index, q25, q75, color=color, alpha=0.12)

        legend_handles.append(
            Line2D([0], [0], color=color, linewidth=2.6, label=f"{party} (Median, IQR & 100 Counties)")
        )

    ax.set_title(
        f"North Carolina Voter Registration Share by Party Across All 100 Counties (2004–2026)\n"
        f"({total_lines:,} County Trajectories — Democratic, Republican & Unaffiliated)",
        fontsize=14,
        fontweight="bold",
    )
    ax.set_xlabel("Date", fontsize=11)
    ax.set_ylabel("Share of County Registered Voters (%)", fontsize=11)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    ax.grid(True, linestyle="--", alpha=0.45)

    ax.legend(
        handles=legend_handles,
        loc="upper right",
        frameon=True,
        fontsize=10.5,
    )

    plt.tight_layout()
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved {PLOT_OUTPUT} ({total_lines:,} lines plotted)")
    plt.close(fig)


if __name__ == "__main__":
    main()
