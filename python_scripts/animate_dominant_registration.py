#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  1 15:22:01 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import shutil
from pathlib import Path
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Patch
from matplotlib.animation import FuncAnimation, PillowWriter, FFMpegWriter

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
PARQUET_PATH = BASE_DIR / "shapefiles" / "nc_counties_2264.parquet"
COUNTY_CSV_PATH = BASE_DIR / "output_csv" / "nc_county_party_percentages.csv"
STATE_CSV_PATH = BASE_DIR / "output_csv" / "nc_voter_registration_percentages.csv"
PNG_DIR = BASE_DIR / "output_png"
PNG_DIR.mkdir(parents=True, exist_ok=True)

GIF_OUTPUT = PNG_DIR / "nc_dominant_party_evolution_2004_2026.gif"
MP4_OUTPUT = PNG_DIR / "nc_dominant_party_evolution_2004_2026.mp4"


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
    if not COUNTY_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Missing '{COUNTY_CSV_PATH}'. Please run plot_county_trends.py first to generate it."
        )

    print(f"Loading NC boundaries from {PARQUET_PATH.name}...")
    gdf = gpd.read_parquet(PARQUET_PATH)
    county_col = detect_county_column(gdf)
    gdf["COUNTY_KEY"] = normalize_county_name(gdf[county_col])

    # Load county party percentages
    df = pd.read_csv(COUNTY_CSV_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["COUNTY_KEY"] = normalize_county_name(df["County"])
    df["Year"] = df["Date"].dt.year

    # Load true statewide voter registration percentages if available
    state_df = None
    if STATE_CSV_PATH.exists():
        state_df = pd.read_csv(STATE_CSV_PATH)
        state_df["Date"] = pd.to_datetime(state_df["Date"])
        state_df = state_df.set_index("Date")

    # Pick the last available snapshot of each year (2004 through 2026)
    annual_dates = sorted(df.groupby("Year")["Date"].max().tolist())
    print(f"Building animation across {len(annual_dates)} annual snapshots ({annual_dates[0].year}–{annual_dates[-1].year})...")

    groups = ["Democratic", "Republican", "Unaffiliated"]
    palette = {
        "Democratic": "#1f77b4",
        "Republican": "#d62728",
        "Unaffiliated": "#7f7f7f",
        "No Data": "#f0f0f0",
    }

    # Precompute merged GeoDataFrames, county counts, and statewide pie shares for every year
    frames_data = []
    for target_date in annual_dates:
        sub = df[df["Date"] == target_date].copy()
        sub["Dominant"] = sub[groups].idxmax(axis=1)
        merged = gdf.merge(sub[["COUNTY_KEY", "Dominant"]], on="COUNTY_KEY", how="left")
        merged["Dominant"] = merged["Dominant"].fillna("No Data")
        merged["PlotColor"] = merged["Dominant"].map(palette)
        counts = merged["Dominant"].value_counts()

        if state_df is not None and target_date in state_df.index:
            s_row = state_df.loc[target_date]
            pie_vals = [float(s_row[g]) for g in groups]
        else:
            pie_vals = [float(sub[g].mean()) for g in groups]

        frames_data.append((target_date, merged, counts, pie_vals))

    # Hold the final 2026 frame for ~3 seconds at the end
    for _ in range(4):
        frames_data.append(frames_data[-1])

    minx, miny, maxx, maxy = gdf.total_bounds
    pad_x = (maxx - minx) * 0.03
    pad_y = (maxy - miny) * 0.05

    start_year = annual_dates[0].year
    end_year = annual_dates[-1].year
    year_ticks = list(range(start_year, end_year + 1, 2))

    # Even pixel dimensions (12.8 x 7.2 inches @ 150 dpi = 1920 x 1080 Full HD)
    fig = plt.figure(figsize=(12.8, 7.2), facecolor="white")
    gs = gridspec.GridSpec(2, 1, height_ratios=[11, 1.3], hspace=0.06)
    ax_map = fig.add_subplot(gs[0])
    ax_time = fig.add_subplot(gs[1])

    # Independent figure-level axes for the lower-left pie chart
    ax_pie = fig.add_axes([0.05, 0.19, 0.22, 0.28], zorder=10)

    legend_handles = [
        Patch(facecolor=palette["Democratic"], edgecolor="white", label="Democratic Plurality"),
        Patch(facecolor=palette["Republican"], edgecolor="white", label="Republican Plurality"),
        Patch(facecolor=palette["Unaffiliated"], edgecolor="white", label="Unaffiliated Plurality"),
    ]

    pie_colors = [palette["Democratic"], palette["Republican"], palette["Unaffiliated"]]

    def update(frame_idx: int):
        ax_map.clear()
        ax_pie.clear()
        ax_time.clear()

        target_date, map_gdf, counts, pie_vals = frames_data[frame_idx]

        # 1. Draw the county choropleth map
        map_gdf.plot(
            ax=ax_map,
            color=map_gdf["PlotColor"],
            edgecolor="white",
            linewidth=0.75,
        )

        ax_map.set_xlim(minx - pad_x, maxx + pad_x)
        ax_map.set_ylim(miny - pad_y, maxy + pad_y)
        ax_map.set_axis_off()

        ax_map.set_title(
            f"North Carolina County Plurality Voter Registration ({target_date.strftime('%B %d, %Y')})\n"
            f"Democratic: {counts.get('Democratic', 0)} counties   |   "
            f"Republican: {counts.get('Republican', 0)} counties   |   "
            f"Unaffiliated: {counts.get('Unaffiliated', 0)} counties",
            fontsize=13,
            fontweight="bold",
            pad=10,
        )

        ax_map.legend(
            handles=legend_handles,
            loc="lower right",
            frameon=True,
            fontsize=10.5,
        )

        # 2. Draw the lower-left pie chart with exact statewide percentage labels
        total_three = sum(pie_vals)

        def fmt_pct(pct: float) -> str:
            true_share = (pct / 100.0) * total_three
            return f"{true_share:.1f}%"

        ax_pie.pie(
            pie_vals,
            colors=pie_colors,
            autopct=fmt_pct,
            pctdistance=0.62,
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white", "linewidth": 1.2},
            textprops={"color": "white", "fontsize": 8.5, "fontweight": "bold"},
        )
        ax_pie.set_title("Statewide Share", fontsize=9.5, fontweight="bold", pad=2, color="#222222")

        # 3. Draw the bottom timeline progress bar
        fractional_year = target_date.year + (target_date.timetuple().tm_yday - 1) / 365.25
        max_fractional_year = end_year + (annual_dates[-1].timetuple().tm_yday - 1) / 365.25

        ax_time.plot(
            [start_year, max_fractional_year],
            [0.5, 0.5],
            color="#dcdcdc",
            linewidth=7,
            solid_capstyle="round",
            zorder=1,
        )
        ax_time.plot(
            [start_year, fractional_year],
            [0.5, 0.5],
            color="#333333",
            linewidth=7,
            solid_capstyle="round",
            zorder=2,
        )
        ax_time.scatter(
            [fractional_year],
            [0.5],
            color="#111111",
            edgecolor="white",
            linewidth=1.5,
            s=110,
            zorder=3,
        )
        ax_time.text(
            fractional_year,
            0.78,
            target_date.strftime("%b %d, %Y"),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#111111",
        )

        ax_time.set_xlim(start_year - 0.8, max_fractional_year + 0.8)
        ax_time.set_ylim(0.0, 1.15)
        ax_time.set_xticks(year_ticks)
        ax_time.set_xticklabels([str(y) for y in year_ticks], fontsize=9.5, color="#444444")
        ax_time.set_yticks([])
        ax_time.tick_params(axis="x", length=4, color="#888888", pad=2)

        for spine in ("top", "right", "left", "bottom"):
            ax_time.spines[spine].set_visible(False)

    anim = FuncAnimation(fig, update, frames=len(frames_data), interval=650, repeat=True)

    # 1. Export Full HD 1920x1080 MP4 video using ffmpeg
    if shutil.which("ffmpeg"):
        mp4_writer = FFMpegWriter(
            fps=1.5,
            codec="libx264",
            bitrate=2500,
            extra_args=["-pix_fmt", "yuv420p", "-crf", "18"],
        )
        anim.save(MP4_OUTPUT, writer=mp4_writer, dpi=150)
        print(f"Saved Full HD MP4 video to {MP4_OUTPUT}")
    else:
        print("Warning: 'ffmpeg' was not found on PATH. Install it with: sudo apt install ffmpeg")

    # 2. Also save the animated GIF version
    gif_writer = PillowWriter(fps=1.5)
    anim.save(GIF_OUTPUT, writer=gif_writer, dpi=150)
    print(f"Saved animated GIF to {GIF_OUTPUT}")

    plt.close(fig)


if __name__ == "__main__":
    main()
