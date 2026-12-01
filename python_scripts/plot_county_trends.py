#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:17:31 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache_html_voter_reg"
CSV_DIR = BASE_DIR / "output_csv"
PNG_DIR = BASE_DIR / "output_png"

for folder in (CSV_DIR, PNG_DIR):
    folder.mkdir(parents=True, exist_ok=True)

CSV_OUTPUT = CSV_DIR / "nc_county_party_percentages.csv"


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

    print(f"Parsing {len(cache_files)} cached snapshots for county-level data...")

    all_rows = []
    parties = {
        "Democratic": "Democrats",
        "Republican": "Republicans",
        "Unaffiliated": "Unaffiliated",
    }

    for filepath in cache_files:
        date_str = filepath.stem
        dt = pd.to_datetime(date_str, format="%Y-%m-%d", errors="coerce")
        if pd.isna(dt):
            continue

        html_text = filepath.read_text(encoding="utf-8")
        df = extract_kendo_data(html_text)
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

    if not all_rows:
        print("No valid county records were extracted.")
        return

    full_df = pd.concat(all_rows, ignore_index=True)
    full_df.to_csv(CSV_OUTPUT, index=False)
    print(f"Saved full county-level dataset to {CSV_OUTPUT} ({len(full_df):,} rows).")

    chart_configs = [
        ("Democratic", "#1f77b4", PNG_DIR / "nc_counties_democratic_trends.png"),
        ("Republican", "#d62728", PNG_DIR / "nc_counties_republican_trends.png"),
        ("Unaffiliated", "#2ca02c", PNG_DIR / "nc_counties_unaffiliated_trends.png"),
    ]

    for party, line_color, output_path in chart_configs:
        pivot_df = full_df.pivot_table(index="Date", columns="County", values=party)
        county_count = pivot_df.shape

        fig, ax = plt.subplots(figsize=(14, 8))

        for county in pivot_df.columns:
            ax.plot(
                pivot_df.index,
                pivot_df[county],
                color=line_color,
                alpha=0.22,
                linewidth=1.0,
            )

        median_series = pivot_df.median(axis=1)
        ax.plot(
            pivot_df.index,
            median_series,
            color="black",
            linewidth=2.4,
            label="County Median",
        )

        latest_date = pivot_df.index.max()
        latest_vals = pivot_df.loc[latest_date].dropna()
        if not latest_vals.empty:
            top_county = latest_vals.idxmax()
            bot_county = latest_vals.idxmin()

            ax.plot(pivot_df.index, pivot_df[top_county], color="#111111", linestyle="--", linewidth=1.4, label=f"Highest Latest: {top_county.title()} ({latest_vals[top_county]:.1f}%)")
            ax.plot(pivot_df.index, pivot_df[bot_county], color="#555555", linestyle=":", linewidth=1.4, label=f"Lowest Latest: {bot_county.title()} ({latest_vals[bot_county]:.1f}%)")

        ax.set_title(f"North Carolina {party} Voter Registration Share by County (2004–2026)\n({county_count} Counties)", fontsize=14, fontweight="bold")
        ax.set_xlabel("Date", fontsize=11)
        ax.set_ylabel(f"{party} Share of Registered Voters (%)", fontsize=11)
        ax.set_ylim(0, 100)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(loc="upper right", frameon=True)

        plt.tight_layout()
        plt.savefig(output_path, dpi=300)
        print(f"Saved {output_path}")
        plt.close(fig)


if __name__ == "__main__":
    main()
