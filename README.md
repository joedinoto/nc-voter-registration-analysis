#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 12:10:43 2026

@author: linuxlaptop
"""

# North Carolina Voter Registration Analysis (8M+ Row Statewide Dataset)

Exploratory data analysis, spatial mapping, and demographic visualization pipeline for North Carolina's statewide voter registration file (`ncvoter_Statewide.txt`, 8M+ rows, ~60 columns), built for **Linux Mint / Spyder** using **Polars**, **GeoPandas**, **Pandas**, and **Matplotlib**.

---

## Hardware & Performance Architecture

* **Environment:** Linux Mint 21.3 x86_64 | Intel i7-7820HQ (8 threads) | 16 GB RAM
* **Out-of-Core Processing:** Raw tab-delimited ingestion uses `polars.scan_csv(..., engine="streaming")` with `Categorical` schema overrides and early column/status filtering (`status_cd` in `["A", "I"]`), keeping peak RAM usage minimal.
* **Cache-Once Strategy:** All downstream maps and charts read from pre-aggregated `.csv` and `.parquet` files inside `output/` so new plots render in under 2 seconds without rescanning the 8M-row source file.

---

## Directory Structure & Cached Datasets

Base project path: `/home/linuxlaptop/Documents/Python Experiments/NC Election Data/`

### Input Data
* `data/ncvoter_Statewide.txt` — Raw NC State Board of Elections statewide voter registration file (tab-delimited).
* `../Python ExperimentsShapefile/cb_2025_us_all_500k.zip` — US Census county boundary shapefile archive.

### Cached Intermediate Files (`output/`)

| File Name | Format | Contents & Purpose |
| :--- | :--- | :--- |
| `nc_counties_2264.parquet` | GeoParquet | Filtered NC county polygons (`STATEFP == "37"`) pre-projected to **NC State Plane (`EPSG:2264`)** for instant map loading. |
| `nc_party_registration_by_county.csv` | CSV | 100-row county summary containing `DEM`, `REP`, `UNA`, `OTHER`, `total_voters`, and percentage shares (`pct_*`). |
| `nc_demographic_cube.parquet` | Parquet | Compact ~20k-row weighted cube grouped by `(birth_year, age, gender_code, race_code, party_group)` with `voter_count` (ages 18+, `status_cd` in `A`/`I`, reference year `2026`). |
| `nc_plurality_majority_summary_2x3.csv` | CSV | Topline 2×3 voter sums for leading-party voters in Majority (`≥50%`) vs. Plurality (`<50%`) counties. |
| `nc_race_sex_party_crosstab.csv` | CSV | Full statewide cross-tabulation of voter counts and shares across every `Race × Sex × Party` combination. |

---

## Scripts & Generated Visualizations

### 1. Core Data Ingestion & County Maps
1. **County Party Share 2×2 Grid**
   * **Output:** `output/nc_party_choropleth_grid.png`
   * **Description:** Single-pass Polars streaming aggregation + 2×2 panel choropleth map showing `pct_DEM`, `pct_REP`, `pct_UNA`, and `pct_OTHER` across all 100 counties with automatic dark/light label contrast.
2. **Plurality vs. Majority County Map (`plot_nc_plurality_majority_map.py`)**
   * **Output:** `output/nc_plurality_majority_map.png`
   * **Description:** Single map classifying every county into 6 categories (`DEM`, `REP`, or `UNA` leading; dark shade for `≥50%` Majority, light shade for `<50%` Plurality) with winning percentages inside each county.
3. **Partisan Margin Map (`plot_nc_margin_map.py`)**
   * **Output:** `output/nc_partisan_margin_map.png`
   * **Description:** Zero-centered diverging (`RdBu` with `TwoSlopeNorm`) choropleth showing `pct_DEM − pct_REP` spreads (`D+` / `R+`).
4. **Top-Two Group Margin Map (`plot_nc_top2_margin_map.py`)**
   * **Output:** `output/nc_top2_margin_map.png`
   * **Description:** Three-way margin map (`1st largest − 2nd largest` among `DEM`, `REP`, and `UNA`), colored by 1st-place hue (Blue, Red, Gray) and shaded by point lead using truncated colormaps (`0.22`–`0.92`) with three stacked colorbars.

### 2. Three-Way Balance, Summary Tables & Categorical Charts
5. **Three-Way Ternary Plot (`plot_nc_ternary.py`)**
   * **Output:** `output/nc_party_ternary_plot.png`
   * **Description:** Pure Matplotlib/NumPy barycentric triangle plotting `(DEM, REP, UNA)` proportions simultaneously for all 100 counties, sized by total voters and divided by dashed tie boundaries meeting at `(33.3%, 33.3%, 33.3%)`.
6. **Plurality vs. Majority Map + Appended 2×3 Tables (`plot_nc_plurality_majority_with_tables.py`)**
   * **Output:** `output/nc_plurality_majority_map_with_tables.png`
   * **Description:** Combines the 6-category NC map on top with two color-matched 2×3 summary tables below (Leading-Group Voter Sums and County Counts).
7. **Grouped Vertical Bar Chart by County Tier (`plot_nc_category_party_bars.py`)**
   * **Output:** `output/nc_category_party_grouped_bars.png`
   * **Description:** Unstacked side-by-side bars comparing all four party groups (`DEM`, `REP`, `UNA`, `OTHER`) inside each of the 6 county Plurality/Majority categories.
8. **Horizontal Stacked Bars by County Tier (`plot_nc_category_party_stacked_hbar.py`)**
   * **Output:** `output/nc_category_party_stacked_hbar.png`
   * **Description:** Horizontal stacked composition of all four parties across the 6 county classifications with segment counts and right-end bar totals.
9. **Party Bars Stacked by County Tier (`plot_nc_party_bars_stacked_by_county_type.py`)**
   * **Output:** `output/nc_party_bars_stacked_by_county_tier.png`
   * **Description:** 4 horizontal bars (`DEM`, `REP`, `UNA`, `OTHER`) stacked and shaded by which of the 6 Majority/Plurality county types those voters reside in.
10. **County Tier Voter Share Pie Chart (`plot_nc_county_tier_pie.py`)**
    * **Output:** `output/nc_county_tier_pie_chart.png`
    * **Description:** 6-slice pie chart using the exact map hex palette with a 2-column legend positioned cleanly below the chart showing voter totals, percentages, and county counts.

### 3. Demographic Cross-Analysis (`nc_demographic_cube.parquet`)
11. **Demographic Cube Builder (`build_nc_demographic_cube.py`)**
    * **Output:** `output/nc_demographic_cube.parquet`
    * **Description:** Streams the 8M-row raw file once to extract and aggregate `status_cd`, `race_code`, `party_cd`, `gender_code`, and `birth_year`.
12. **Party Affiliation by Single Year of Age (`plot_nc_party_by_age.py`)**
    * **Output:** `output/nc_party_by_single_age_18_95plus.png`
    * **Description:** Multi-line chart (`18` to `95+`) tracking `DEM %`, `REP %`, `UNA %`, and `OTHER %` with exact linearly interpolated (`np.flatnonzero`) curve intersection markers.
13. **Gender × Age × Party with Crossover Tables (`plot_nc_gender_age_party_with_tables.py`)**
    * **Output:** `output/nc_gender_age_party_with_tables.png`
    * **Description:** Side-by-side 1×2 line panels (`Female` vs. `Male`, ages `18` to `95+`) with compact numbered intersection markers (`#1`, `#2`, ...) on the curves and matching intersection lookup tables directly underneath each chart.
14. **Race × Sex × Party 100% Stacked Cross-Tab (`plot_nc_race_sex_party_crosstab.py`)**
    * **Output:** `output/nc_race_sex_party_crosstab.png` & `output/nc_race_sex_party_crosstab.csv`
    * **Description:** 100% horizontal stacked bar chart paired with an exact formatted voter-count cross-tabulation table underneath.
15. **Race × Sex × Party Grouped Horizontal Bars (`plot_nc_race_sex_party_grouped_hbar.py`)**
    * **Output:** `output/nc_race_sex_party_grouped_hbar.png`
    * **Description:** Dedicated full-canvas side-by-side horizontal bar chart comparing `DEM %`, `REP %`, `UNA %`, and `OTHER %` across all major `Race × Sex` subgroups with alternating row bands and direct tip labels.

---

## Standard Color Palette & Matplotlib Layout Rules

### Consistent Party & Tier Hex Colors
* **DEM Majority (`≥50%`):** `#08519c` (white text) | **DEM Plurality / Line:** `#9ecae1` / `#1f78b4`
* **REP Majority (`≥50%`):** `#a50f15` (white text) | **REP Plurality / Line:** `#fc9272` / `#e31a1c`
* **UNA Majority (`≥50%`):** `#525252` (white text) | **UNA Plurality / Line:** `#cccccc` / `#636363`
* **Minor / Other Parties (`OTHER`):** `#33a02c`

### Verified Matplotlib Multi-Panel Layout Pattern
When combining a main figure title, a horizontal multi-column legend, charts, and bottom tables without overlap:
* Reserve explicit figure margins via `fig.add_gridspec(..., top=0.83, bottom=0.06, hspace=0.28)` instead of `layout="constrained"` when using `fig.legend`.
* Place `fig.suptitle(..., y=0.97)` at the top of the reserved band and `fig.legend(..., loc="upper center", bbox_to_anchor=(0.515, 0.935))` directly beneath it.
* Always call `plt.savefig(..., dpi=300, bbox_inches="tight")` **before** `plt.show()`.
