#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 15:02:16 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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
PNG_DIR = BASE_DIR / "output_png"
PNG_DIR.mkdir(parents=True, exist_ok=True)

PLOT_OUTPUT = PNG_DIR / "nc_2026_party_shares_3panel_vertical.png"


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

    # Load county party percentages and select the latest 2026 snapshot
    df = pd.read_csv(CSV_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["COUNTY_KEY"] = normalize_county_name(df["County"])

    latest_date = df["Date"].max()
    print(f"Plotting county registration shares for latest snapshot: {latest_date.date()}...")

    latest_df = df[df["Date"] == latest_date].copy()
    merged = gdf.merge(
        latest_df[["COUNTY_KEY", "Democratic", "Republican", "Unaffiliated"]],
        on="COUNTY_KEY",
        how="left",
    )

    # Frame tightly around North Carolina's 100 counties
    minx, miny, maxx, maxy = gdf.total_bounds
    pad_x = (maxx - minx) * 0.03
    pad_y = (maxy - miny) * 0.05

    # Shared 10%–65% color scale across all three panels
    vmin, vmax = 10, 65

    panel_configs = [
        ("Democratic", "Blues", "Democratic Share (%)"),
        ("Republican", "Reds", "Republican Share (%)"),
        ("Unaffiliated", "Greys", "Unaffiliated Share (%)"),
    ]

    # 3 rows x 1 column vertical stack suited for North Carolina's wide east-west shape
    fig, axes = plt.subplots(3, 1, figsize=(11, 16))

    for ax, (party, cmap_name, cbar_label) in zip(axes, panel_configs):
        vals = merged[party].dropna()
        med_val = vals.median()
        top_row = merged.loc[vals.idxmax()]
        bot_row = merged.loc[vals.idxmin()]

        merged.plot(
            column=party,
            ax=ax,
            cmap=cmap_name,
            vmin=vmin,
            vmax=vmax,
            edgecolor="#444444",
            linewidth=0.65,
            legend=True,
            missing_kwds={"color": "#f5f5f5", "label": "No Data"},
            legend_kwds={
                "label": cbar_label,
                "orientation": "vertical",
                "shrink": 0.72,
                "pad": 0.02,
                "format": ticker.FormatStrFormatter("%.0f%%"),
            },
        )

        # Annotate the highest and lowest county on each panel
        for target_row in (top_row, bot_row):
            pt = target_row.geometry.representative_point()
            is_dark = target_row[party] > (vmin + (vmax - vmin) * 0.60)
            ax.annotate(
                f"{target_row['COUNTY_KEY'].title()}\n({target_row[party]:.1f}%)",
                xy=(pt.x, pt.y),
                ha="center",
                va="center",
                fontsize=8.0,
                fontweight="bold",
                color="white" if is_dark else "black",
            )

        ax.set_xlim(minx - pad_x, maxx + pad_x)
        ax.set_ylim(miny - pad_y, maxy + pad_y)
        ax.set_axis_off()
        ax.set_title(
            f"{party}  —  County Median: {med_val:.1f}%  |  "
            f"High: {top_row['COUNTY_KEY'].title()} ({top_row[party]:.1f}%)  |  "
            f"Low: {bot_row['COUNTY_KEY'].title()} ({bot_row[party]:.1f}%)",
            fontsize=12,
            fontweight="bold",
            pad=8,
        )

    fig.suptitle(
        f"North Carolina County Voter Registration Shares by Party ({latest_date.strftime('%B %d, %Y')})",
        fontsize=15,
        fontweight="bold",
        y=0.985,
    )

    plt.tight_layout(rect=[0, 0.01, 1, 0.965])
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved vertical 3-panel map to {PLOT_OUTPUT}")
    plt.show()


if __name__ == "__main__":
    main()
