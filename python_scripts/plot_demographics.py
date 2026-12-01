#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:39:36 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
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

CSV_OUTPUT = CSV_DIR / "nc_statewide_demographics.csv"
PLOT_OUTPUT = PNG_DIR / "nc_demographic_registration_trends.png"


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

    print(f"Extracting demographic trends from {len(cache_files)} cached snapshots...")

    # Map clean CSV labels to exact JSON keys
    race_fields = {
        "White": "White",
        "Black": "Black",
        "Asian": "Asian",
        "American Indian": "AmericanIndian",
        "Multiracial": "Multiracial",
        "Native Hawaiian": "NativeHawaiian",
        "Other Race": "Other",
        "Undesignated Race": "Undesignated",
    }
    ethnicity_fields = {
        "Hispanic": "Hispanic",
    }
    gender_fields = {
        "Female": "Female",
        "Male": "Male",
        "Undisclosed Gender": "UnDisclosedGender",
    }

    all_fields = {**race_fields, **ethnicity_fields, **gender_fields}
    records = []

    for filepath in cache_files:
        dt = pd.to_datetime(filepath.stem, format="%Y-%m-%d", errors="coerce")
        if pd.isna(dt):
            continue

        html_text = filepath.read_text(encoding="utf-8")
        df = extract_kendo_data(html_text)
        if df is None or df.empty or "Total" not in df.columns:
            continue

        # Exclude Statewide Total row to prevent double-counting
        if "CountyName" in df.columns:
            df = df[~df["CountyName"].astype(str).str.upper().str.contains("TOTAL")]

        total_voters = pd.to_numeric(df["Total"], errors="coerce").sum()
        if pd.isna(total_voters) or total_voters == 0:
            continue

        row = {"Date": dt, "Total_Voters": int(total_voters)}
        for label, json_key in all_fields.items():
            if json_key in df.columns:
                count = pd.to_numeric(df[json_key], errors="coerce").sum()
                row[f"{label}_Pct"] = (count / total_voters) * 100.0
            else:
                row[f"{label}_Pct"] = 0.0

        records.append(row)

    if not records:
        print("No valid demographic records were extracted.")
        return

    demo_df = pd.DataFrame(records).set_index("Date").sort_index()
    demo_df.to_csv(CSV_OUTPUT)
    print(f"Saved demographic dataset to {CSV_OUTPUT}")

    # Create a 3-panel vertical figure: Race, Hispanic Ethnicity, and Gender
    fig, axes = plt.subplots(3, 1, figsize=(13, 14), sharex=True)

    # Panel 1: Racial Composition
    race_plot_cols = [
        ("White_Pct", "White", "#4e79a7"),
        ("Black_Pct", "Black", "#f28e2b"),
        ("Undesignated Race_Pct", "Undesignated", "#bab0ac"),
        ("Asian_Pct", "Asian", "#59a14f"),
        ("Multiracial_Pct", "Multiracial", "#b07aa1"),
        ("American Indian_Pct", "American Indian", "#e15759"),
    ]
    for col, label, color in race_plot_cols:
        if col in demo_df.columns:
            axes[0].plot(demo_df.index, demo_df[col], label=label, color=color, linewidth=2)

    axes[0].set_title("North Carolina Registered Voters by Race (2004–2026)", fontsize=13, fontweight="bold")
    axes[0].set_ylabel("Share of Voters (%)")
    axes[0].legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=True)
    axes[0].grid(True, linestyle="--", alpha=0.5)

    # Panel 2: Hispanic Ethnicity Share
    if "Hispanic_Pct" in demo_df.columns:
        axes[1].plot(demo_df.index, demo_df["Hispanic_Pct"], label="Hispanic / Latino", color="#d62728", linewidth=2.2)
    axes[1].set_title("North Carolina Hispanic / Latino Share of Registered Voters (2004–2026)", fontsize=13, fontweight="bold")
    axes[1].set_ylabel("Share of Voters (%)")
    axes[1].legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=True)
    axes[1].grid(True, linestyle="--", alpha=0.5)

    # Panel 3: Gender Composition
    gender_plot_cols = [
        ("Female_Pct", "Female", "#9467bd"),
        ("Male_Pct", "Male", "#17becf"),
        ("Undisclosed Gender_Pct", "Undisclosed Gender", "#7f7f7f"),
    ]
    for col, label, color in gender_plot_cols:
        if col in demo_df.columns:
            axes[2].plot(demo_df.index, demo_df[col], label=label, color=color, linewidth=2)

    axes[2].set_title("North Carolina Registered Voters by Gender (2004–2026)", fontsize=13, fontweight="bold")
    axes[2].set_xlabel("Date", fontsize=11)
    axes[2].set_ylabel("Share of Voters (%)")
    axes[2].legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=True)
    axes[2].grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(PLOT_OUTPUT, dpi=300, bbox_inches="tight")
    print(f"Saved demographic chart to {PLOT_OUTPUT}")
    plt.show()


if __name__ == "__main__":
    main()
