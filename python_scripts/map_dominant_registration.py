#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 14:52:39 2026

@author: linuxlaptop
"""
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
PARQUET_PATH = BASE_DIR / "shapefiles" / "nc_counties_2264.parquet"
CSV_PATH = BASE_DIR / "output_csv" / "nc_county_party_percentages.csv"
PNG_DIR = BASE_DIR / "output_png"
PNG_DIR.mkdir(parents=True, exist_ok=True)

PLOT_OUTPUT = PNG_DIR / "nc_dominant_party_map_2004_vs_2026.png"


def detect_county_column(gdf: gpd.GeoDataFrame) -> str:
    """Finds the column containing North Carolina county names (e.g., ALAMANCE, WAKE)."""
    candidate_cols = [c for c in gdf.columns if c.lower() != "geometry"]
    preferred = ["COUNTY", "CO_NAME", "NAME", "CNTY_NAME", "COUNTY_NAM", "NAMELSAD"]
    ordered_cols = sorted(
        candidate_cols,
        key=lambda c: (0 if c.upper() in preferred else 1, c)
    )

    for col in ordered_cols:
        sample = gdf[col].dropna().astype(str).str.upper()
        if sample.str.contains("WAKE").any() and sample.str.contains("MECKLENBURG").any():
            return col

    raise ValueError(f"Could not identify county name column. Columns: {list(gdf.columns)}")


def normalize_county_name(series: pd.Series) -> pd.Series:
    """Cleans county names so boundary labels match NCSBE county names."""
    return (
        series.astype(str)
        .str.upper()
        .str.replace(" COUNTY", "", regex=False)
        .str.replace(".", "", regex=False)
        .str.strip()
    )


def main():
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(f"Missing '{PARQUET_PATH}'.")
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Missing '{CSV_PATH}'. Please run plot_county_trends.py first to generate it."
        )

    print(f"Loading NC boundaries from {PARQUET_PATH.name}...")
    gdf = gpd.read_parquet(PARQUET_PATH)

    county_col = detect_county_column(gdf)
    print(f"Matched county column: '{county_col}' ({len(gdf)} counties)")
    gdf["COUNTY_KEY"] = normalize_county_name(gdf[county_col])

    # Load county party percentages
    df = pd.read_csv(CSV_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["COUNTY_KEY"] = normalize_county_name(df["County"])

    earliest_date = df["Date"].min()
    latest_date = df["Date"].max()
    print(f"Comparing earliest snapshot ({earliest_date.date()}) vs. latest snapshot ({latest_date.date()})...")

    groups = ["Democratic", "Republican", "Unaffiliated"]
    palette = {
        "Democratic": "#1f77b4",
        "Republican": "#d62728",
        "Unaffiliated": "#7f7f7f",
        "No Data": "#f0f0f0",
    }


    def get_snapshot_gdf(target_date: pd.Timestamp) -> tuple[gpd.GeoDataFrame, pd.Series]:
        sub = df[df["Date"] == target_date].copy()
        sub["Dominant"] = sub[groups].idxmax(axis=1)
        merged = gdf.merge(sub[["COUNTY_KEY", "Dominant"] + groups], on="COUNTY_KEY", how="left")
        merged["Dominant"] = merged["Dominant"].fillna("No Data")
        merged["PlotColor"] = merged["Dominant"].map(palette)
        counts = merged["Dominant"].value_counts()
        return merged, counts

    gdf_early, counts_early = get_snapshot_gdf(earliest_date)
    gdf_late, counts_late = get_snapshot_gdf(latest_date)

    # Frame tightly around North Carolina's 100 counties
    minx, miny, maxx, maxy = gdf.total_bounds
    pad_x = (maxx - minx) * 0.03
    pad_y = (maxy - miny) * 0.05

    fig, axes = plt.subplots(1, 2, figsize=(18, 6.8))

    panels = [
        (axes[0], gdf_early, counts_early, earliest_date.strftime("%B %d, %Y")),
        (axes[1], gdf_late, counts_late, latest_date.strftime("%B %d, %Y")),
    ]

    for ax, map_gdf, counts, date_label in panels:
        map_gdf.plot(
            ax=ax,
            color=map_gdf["PlotColor"],
            edgecolor="white",
            linewidth=0.7,
        )
        ax.set_xlim(minx - pad_x, maxx + pad_x)
        ax.set_ylim(miny - pad_y, maxy + pad_y)
        ax.set_title(
            f"Dominant Registration Group: {date_label}\n"
            f"(Dem: {counts.get('Democratic', 0)} | Rep: {counts.get('Republican', 0)} | Unaff: {counts.get('Unaffiliated', 0)})",
            fontsize=12,
            fontweight="bold",
        )
        ax.set_axis_off()

    legend_handles = [
        Patch(facecolor=palette["Democratic"], edgecolor="white", label="Democratic Plurality"),
        Patch(facecolor=palette["Republican"], edgecolor="white", label="Republican Plurality"),
        Patch(facecolor=palette["Unaffiliated"], edgecolor="white", label="Unaffiliated Plurality"),
    ]

    fig.suptitle(
        "North Carolina County Plurality Voter Registration: 2004 vs. 2026",
        fontsize=16,
        fontweight="bold",
        y=0.97,
    )
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=3,
        frameon=True,
        fontsize=11,
        bbox_to_anchor=(0.5, 0.02),
    )

    plt.tight_layout(rect=[0, 0.08, 1, 0.92])
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved side-by-side map to {PLOT_OUTPUT}")
    plt.show()


if __name__ == "__main__":
    main()
