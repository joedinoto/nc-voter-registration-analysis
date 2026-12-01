#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 15:00:59 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
PARQUET_PATH = BASE_DIR / "shapefiles" / "nc_counties_2264.parquet"
CSV_PATH = BASE_DIR / "output_csv" / "nc_county_party_percentages.csv"
OUT_CSV_DIR = BASE_DIR / "output_csv"
PNG_DIR = BASE_DIR / "output_png"

for folder in (OUT_CSV_DIR, PNG_DIR):
    folder.mkdir(parents=True, exist_ok=True)

SHIFT_CSV_OUTPUT = OUT_CSV_DIR / "nc_county_unaffiliated_shift_2004_2026.csv"
PLOT_OUTPUT = PNG_DIR / "nc_unaffiliated_shift_map_2004_2026.png"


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
    gdf["COUNTY_KEY"] = normalize_county_name(gdf[county_col])

    # Load county party percentages
    df = pd.read_csv(CSV_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["COUNTY_KEY"] = normalize_county_name(df["County"])

    earliest_date = df["Date"].min()
    latest_date = df["Date"].max()
    print(f"Computing Unaffiliated percentage-point shift: {earliest_date.date()} -> {latest_date.date()}...")

    early_sub = (
        df[df["Date"] == earliest_date][["COUNTY_KEY", "Unaffiliated"]]
        .rename(columns={"Unaffiliated": "Unaff_2004"})
    )
    late_sub = (
        df[df["Date"] == latest_date][["COUNTY_KEY", "Unaffiliated"]]
        .rename(columns={"Unaffiliated": "Unaff_2026"})
    )

    shift_df = pd.merge(early_sub, late_sub, on="COUNTY_KEY", how="inner")
    shift_df["Shift_Pct_Pts"] = shift_df["Unaff_2026"] - shift_df["Unaff_2004"]
    shift_df = shift_df.sort_values("Shift_Pct_Pts", ascending=False)

    # Export summary table
    shift_df.to_csv(SHIFT_CSV_OUTPUT, index=False)
    print(f"Saved county shift table to {SHIFT_CSV_OUTPUT}")

    top_row = shift_df.iloc[0]
    bot_row = shift_df.iloc[-1]
    median_shift = shift_df["Shift_Pct_Pts"].median()

    # Merge onto county polygons
    merged = gdf.merge(shift_df, on="COUNTY_KEY", how="left")

    minx, miny, maxx, maxy = gdf.total_bounds
    pad_x = (maxx - minx) * 0.03
    pad_y = (maxy - miny) * 0.05

    fig, ax = plt.subplots(figsize=(14, 7.5))

    # Plot continuous grayscale-slate sequential choropleth
    merged.plot(
        column="Shift_Pct_Pts",
        ax=ax,
        cmap="Greys",
        edgecolor="#444444",
        linewidth=0.65,
        legend=True,
        missing_kwds={"color": "#f5f5f5", "label": "No Data"},
        legend_kwds={
            "label": "Unaffiliated Share Gain (Percentage Points)",
            "orientation": "horizontal",
            "shrink": 0.65,
            "pad": 0.04,
            "format": ticker.FormatStrFormatter("+%.0f pts"),
        },
    )

    # Annotate top 5 and bottom 3 counties directly on the map
    highlight_counties = pd.concat([shift_df.head(5), shift_df.tail(3)])
    highlight_gdf = merged[merged["COUNTY_KEY"].isin(highlight_counties["COUNTY_KEY"])].copy()
    highlight_gdf["rep_point"] = highlight_gdf.geometry.representative_point()

    for _, row in highlight_gdf.iterrows():
        pt = row["rep_point"]
        # Use white text on darker counties, black text on lighter counties
        is_dark = row["Shift_Pct_Pts"] > shift_df["Shift_Pct_Pts"].quantile(0.65)
        txt_color = "white" if is_dark else "black"
        ax.annotate(
            f"{row['COUNTY_KEY'].title()}\n({row['Shift_Pct_Pts']:+.1f})",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=txt_color,
        )

    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y, maxy + pad_y)
    ax.set_axis_off()

    ax.set_title(
        f"North Carolina Unaffiliated Voter Registration Shift ({earliest_date.strftime('%b %Y')} – {latest_date.strftime('%b %Y')})\n"
        f"Median County Gain: {median_shift:+.1f} pts  |  "
        f"Largest: {top_row['COUNTY_KEY'].title()} ({top_row['Shift_Pct_Pts']:+.1f} pts)  |  "
        f"Smallest: {bot_row['COUNTY_KEY'].title()} ({bot_row['Shift_Pct_Pts']:+.1f} pts)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )

    plt.tight_layout()
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved continuous shift map to {PLOT_OUTPUT}")
    plt.show()


if __name__ == "__main__":
    main()
