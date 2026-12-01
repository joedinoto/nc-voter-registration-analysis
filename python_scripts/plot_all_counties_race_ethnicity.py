#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:48:39 2026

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
PNG_DIR = BASE_DIR / "output_png"
PNG_DIR.mkdir(parents=True, exist_ok=True)

LINEAR_OUTPUT = PNG_DIR / "nc_all_counties_race_ethnicity_linear.png"
LOG_OUTPUT = PNG_DIR / "nc_all_counties_race_ethnicity_log.png"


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

    print(f"Parsing {len(cache_files)} cached snapshots for all 9 race & ethnicity groups across 100 counties...")

    groups = [
        ("White", "White", "#1f77b4"),
        ("Black", "Black", "#ff7f0e"),
        ("Undesignated Race", "Undesignated", "#7f7f7f"),
        ("Hispanic / Latino", "Hispanic", "#d62728"),
        ("Asian", "Asian", "#2ca02c"),
        ("Multiracial", "Multiracial", "#9467bd"),
        ("American Indian", "AmericanIndian", "#8c564b"),
        ("Other Race", "Other", "#e377c2"),
        ("Native Hawaiian", "NativeHawaiian", "#17becf"),
    ]

    all_rows = []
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

        for label, json_key, _ in groups:
            if json_key in df.columns:
                counts = pd.to_numeric(df[json_key], errors="coerce").fillna(0)
                snapshot[label] = (counts.values / totals.values) * 100.0
            else:
                snapshot[label] = 0.0

        all_rows.append(snapshot)

    if not all_rows:
        print("No valid county records were extracted.")
        return

    full_df = pd.concat(all_rows, ignore_index=True)

    # Precompute pivot tables (Date x 100 Counties) for each group
    pivots = {
        label: full_df.pivot_table(index="Date", columns="County", values=label)
        for label, _, _ in groups
    }

    def build_chart(use_log: bool, output_path: Path):
        fig, ax = plt.subplots(figsize=(16, 9))
        legend_handles = []
        total_lines = 0

        for label, _, color in groups:
            pivot_df = pivots[label]
            total_lines += pivot_df.shape[1]

            # Plot all 100 county trajectories with very low opacity so clusters stay readable
            for county in pivot_df.columns:
                series = pivot_df[county]
                if use_log:
                    series = series.where(series > 0)
                ax.plot(
                    pivot_df.index,
                    series,
                    color=color,
                    alpha=0.09,
                    linewidth=0.8,
                )

            # Plot the bold 100-county median line on top for each group
            median_series = pivot_df.median(axis=1)
            if use_log:
                median_series = median_series.where(median_series > 0)
            ax.plot(
                pivot_df.index,
                median_series,
                color=color,
                alpha=1.0,
                linewidth=2.3,
            )

            legend_handles.append(
                Line2D([0], [0], color=color, linewidth=2.5, label=f"{label} (Median + 100 Counties)")
            )

        scale_label = "Logarithmic Scale" if use_log else "Linear Scale"
        ax.set_title(
            f"North Carolina Voter Registration by Race & Ethnicity Across All 100 Counties (2004–2026)\n"
            f"({total_lines:,} County Trajectories — {scale_label})",
            fontsize=14,
            fontweight="bold",
        )
        ax.set_xlabel("Date", fontsize=11)
        ax.set_ylabel("Share of County Registered Voters (%)", fontsize=11)

        if use_log:
            ax.set_yscale("log")
            ax.set_ylim(0.05, 100)
            ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, _: f"{y:g}%"))
        else:
            ax.set_ylim(0, 100)
            ax.yaxis.set_major_formatter(ticker.PercentFormatter())

        ax.grid(True, which="both" if use_log else "major", linestyle="--", alpha=0.45)
        ax.legend(
            handles=legend_handles,
            loc="center left",
            bbox_to_anchor=(1.01, 0.5),
            frameon=True,
            fontsize=10,
        )

        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"Saved {output_path} ({total_lines:,} lines plotted)")
        plt.close(fig)

    build_chart(use_log=False, output_path=LINEAR_OUTPUT)
    build_chart(use_log=True, output_path=LOG_OUTPUT)


if __name__ == "__main__":
    main()
