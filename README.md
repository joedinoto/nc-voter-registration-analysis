# North Carolina Voter Registration Analysis (2004–2026 Historical Trends & 8M+ Row Statewide Snapshot)

Spatial mapping, 22-year longitudinal trend analysis (`2004`–`2026`), and multi-dimensional demographic cross-analysis for North Carolina's statewide voter registration data (`ncvoter_Statewide.txt`, 8M+ rows, plus 1,100+ historical NCSBE snapshots), built on **Linux Mint** using **Polars**, **GeoPandas**, **Pandas**, and **Matplotlib**.

## 2004–2026 County Plurality Evolution (HD Video & Animation)

https://github.com

*(Animated GIF preview:)*

![NC Dominant Party Evolution 2004-2026](output_png/nc_dominant_party_evolution_2004_2026.gif)

---

## Repository Structure

```text
NC Election Data/
├── README.md                  # Project documentation & visual index
├── fetch_nc_voters.md         # Technical notes on scraping 1,100+ historical NCSBE snapshots
├── requirements.txt           # Python dependencies
├── python_scripts/            # Data ingestion, historical scraping, spatial mapping, and chart scripts
├── output_png/                # Rendered 300-DPI PNG maps, charts, tables, GIF, and HD MP4 video
├── output_csv/                # Pre-aggregated county & demographic summary CSVs
├── shapefiles/                # Cached GeoParquet & Parquet cubes pre-projected to EPSG:2264
├── data dictionary/           # NCSBE field definitions & layout documentation
├── cache_html_voter_reg/      # Local HTML snapshot cache (excluded via .gitignore)
└── data/                      # Local raw 4GB voter dataset directory (excluded via .gitignore)
```

---

## Data Sources & Performance Architecture

* **Historical Time-Series Snapshots (`2004`–`2026`):** Over 1,100 point-in-time county registration snapshots retrieved from the [North Carolina State Board of Elections (NCSBE) Voter Registration Statistics](https://ncsbe.gov "NCSBE Historical Voter Registration Statistics") portal (see [`fetch_nc_voters.md`](fetch_nc_voters.md) for extraction architecture).
* **Raw Statewide Voter File (`data/ncvoter_Statewide.txt`):** Public statewide voter registration file from the [North Carolina State Board of Elections (NCSBE)](https://ncsbe.gov "NCSBE Voter Registration Data"). Filtered to Active (`A`) and Inactive (`I`) voters aged `18+` (reference year `2026`).
* **County Boundaries (`shapefiles/nc_counties_2264.parquet`):** US Census Bureau 1:500k county cartographic boundary shapefile (`cb_2025_us_all_500k.zip`), filtered to North Carolina (`STATEFP == "37"`) and pre-projected to **NC State Plane (`EPSG:2264`)**.
* **Out-of-Core Streaming:** Raw ingestion uses `polars.scan_csv(..., engine="streaming")` with `Categorical` schema overrides so 8M+ rows process cleanly within 16 GB RAM, caching lightweight `.parquet` and `.csv` summaries for sub-second plotting.

---

## Cached Datasets (`shapefiles/` & `output_csv/`)

| File Path | Format | Description |
| :--- | :--- | :--- |
| `shapefiles/nc_counties_2264.parquet` | GeoParquet | NC's 100 county polygons pre-projected to `EPSG:2264`. |
| `shapefiles/nc_demographic_cube.parquet` | Parquet | Compact ~20k-row weighted cube grouped by `(birth_year, age, gender_code, race_code, party_group)` with `voter_count`. |
| `output_csv/nc_voter_registration_percentages.csv` | CSV | Statewide voter registration totals and party shares across all 1,100+ snapshots (`2004`–`2026`). |
| `output_csv/nc_county_party_percentages.csv` | CSV | County-level Democratic, Republican, and Unaffiliated shares across all 100 counties (`2004`–`2026`). |
| `output_csv/nc_county_unaffiliated_shift_2004_2026.csv` | CSV | Ranked percentage-point shift in Unaffiliated registration by county from `2004` to `2026`. |
| `output_csv/nc_county_gender_percentages.csv` | CSV | County-level Female, Male, and Undisclosed Gender shares (`2004`–`2026`). |
| `output_csv/nc_county_hispanic_percentages.csv` | CSV | County-level Hispanic / Latino voter registration shares (`2004`–`2026`). |
| `output_csv/nc_party_registration_by_county.csv` | CSV | 2026 snapshot county-level totals and percentage shares (`DEM`, `REP`, `UNA`, `OTHER`) across all 100 counties. |
| `output_csv/nc_plurality_majority_summary_2x3.csv` | CSV | 2×3 summary of leading-party voter totals in Majority (`≥50%`) vs. Plurality (`<50%`) counties. |
| `output_csv/nc_race_sex_party_crosstab.csv` | CSV | Full statewide voter count and share cross-tabulation across every `Race × Sex × Party` combination. |

---

## Scripts & Visual Outputs

### 1. Historical Time-Series & Evolution Maps (`2004`–`2026`)

| Script | Output Visual | Summary |
| :--- | :--- | :--- |
| `fetch_nc_voters.py` | `output_png/nc_party_registration_trends.png` | Scrapes and plots statewide Democratic, Republican, and Unaffiliated registration shares (`2004`–`2026`). |
| `animate_dominant_registration.py` | `output_png/nc_dominant_party_evolution_2004_2026.mp4` | Full HD (`1920×1080`) animation + GIF of county plurality registration (`2004`–`2026`) with statewide pie chart and timeline bar. |
| `map_dominant_registration.py` | `output_png/nc_dominant_party_map_2004_vs_2026.png` | Side-by-side county plurality map comparing `January 2004` vs. `2026` (`DEM` blue, `REP` red, `UNA` gray). |
| `map_unaffiliated_shift.py` | `output_png/nc_unaffiliated_shift_map_2004_2026.png` | Continuous grayscale choropleth of exact percentage-point gains in Unaffiliated share (`2004`–`2026`). |
| `map_2026_party_shares.py` | `output_png/nc_2026_party_shares_3panel_vertical.png` | Vertical 3×1 choropleth stack comparing 2026 Democratic, Republican, and Unaffiliated shares on a shared scale. |
| `plot_county_trends.py` | `output_png/nc_counties_democratic_trends.png` | 100-county trajectory spaghetti plots for Democratic, Republican, and Unaffiliated shares (`2004`–`2026`). |
| `plot_all_counties_parties.py` | `output_png/nc_all_counties_parties_combined.png` | 300-line combined plot (`100 counties × 3 parties`) with median lines and interquartile range bands. |
| `plot_county_gender_trends.py` | `output_png/nc_counties_female_trends.png` | Three 100-county time-series charts tracking Female, Male, and Undisclosed Gender registration shares. |
| `plot_county_race_trends.py` | `output_png/nc_counties_race_white.png` | Eight 100-county time-series charts covering every racial category in the NCSBE historical dataset. |
| `plot_county_hispanic_trends.py` | `output_png/nc_counties_ethnicity_hispanic.png` | 100-county time-series chart tracking Hispanic / Latino voter registration growth (`2004`–`2026`). |
| `plot_all_counties_race_ethnicity.py` | `output_png/nc_all_counties_race_ethnicity_log.png` | 900-line combined race & ethnicity plots (`100 counties × 9 groups`) on both linear and logarithmic scales. |

![NC Dominant Party Map 2004 vs 2026](output_png/nc_dominant_party_map_2004_vs_2026.png)

![NC Unaffiliated Shift Map 2004-2026](output_png/nc_unaffiliated_shift_map_2004_2026.png)

![NC All Counties Combined Party Trends](output_png/nc_all_counties_parties_combined.png)

![NC 2026 Party Shares 3-Panel Vertical Map](output_png/nc_2026_party_shares_3panel_vertical.png)

![NC All Counties Race & Ethnicity Log Scale](output_png/nc_all_counties_race_ethnicity_log.png)

---

### 2. 2026 Spatial Maps & County Classification (`python_scripts/`)

| Script | Output Image | Summary |
| :--- | :--- | :--- |
| `plot_nc_plurality_majority_map.py` | `output_png/nc_plurality_majority_map.png` | Classifies all 100 counties into 6 categories (`DEM`, `REP`, or `UNA` leading; dark shade = `≥50%` Majority, light shade = `<50%` Plurality). |
| `plot_nc_margin_map.py` | `output_png/nc_partisan_margin_map.png` | Zero-centered diverging (`RdBu`) choropleth of `pct_DEM − pct_REP` spreads (`D+` / `R+`). |
| `plot_nc_top2_margin_map.py` | `output_png/nc_top2_margin_map.png` | Three-way margin map (`1st − 2nd` among `DEM`, `REP`, `UNA`) shaded by point lead. |
| `plot_nc_plurality_majority_with_tables.py` | `output_png/nc_plurality_majority_map_with_tables.png` | Combines the 6-category NC map with color-matched 2×3 voter-sum and county-count tables below. |
| `plot_nc_ternary.py` | `output_png/nc_party_ternary_plot.png` | Barycentric ternary plot of `(DEM, REP, UNA)` proportions across all 100 counties, sized by voter count. |

![NC 2x2 party percentage grid](output_png/nc_party_choropleth_grid.png)

![NC Libertarian and Green Parties map](output_png/nc_minor_parties_LIB_GRE_2x1.png)

![NC Median age of registered voter by county](output_png/nc_median_age_choropleth.png)

![NC Boxplot by median age](output_png/boxplot_by_median_age.png)

![NC plurality pie chart](output_png/nc_county_tier_pie_chart.png)

![NC Plurality vs Majority Map with Tables](output_png/nc_plurality_majority_map_with_tables_v2.png)

![NC Top 2 margin map](output_png/nc_top2_margin_map.png)

![NC Ternary plot](output_png/nc_party_ternary_plot.png)

---


### 3. County Tier & Party Composition Charts (`python_scripts/`)
Includes scripts for generating side-by-side party comparison bars, horizontal stacked compositions, county tier stacked bars, and voter share pie charts.

| Script | Output Image | Summary |
| :--- | :--- | :--- |
| `plot_nc_category_party_bars.py` | `output_png/nc_category_party_grouped_bars.png` | Unstacked side-by-side bars comparing `DEM`, `REP`, `UNA`, and `OTHER` voters inside each of the 6 county categories. |
| `plot_nc_category_party_stacked_hbar.py` | `output_png/nc_category_party_stacked_hbar.png` | Horizontal stacked party composition across the 6 county categories with total callouts. |
| `plot_nc_party_bars_stacked_by_county_type.py` | `output_png/nc_party_bars_stacked_by_county_tier.png` | Horizontal party bars (`DEM`, `REP`, `UNA`, `OTHER`) stacked and shaded by the Majority/Plurality county tier where voters live. |
| `plot_nc_county_tier_pie.py` | `output_png/nc_county_tier_pie_chart.png` | 6-slice voter share pie chart matching the map palette with a bottom 2-column legend. |

---


### 4. Demographic Cross-Analysis: Age, Sex & Race (`python_scripts/`)
Includes scripts for building demographic cubes and plotting age-based multi-line charts, comparative female vs. male age curves, 100% horizontal stacked bar charts, and grouped horizontal bar charts for race and sex subgroups.

![NC Gender x Age x Party Curves](output_png/nc_gender_age_party_with_tables.png)

![NC Race x Sex x Party Grouped Bars](output_png/nc_race_sex_party_grouped_hbar.png)

---

## Color Palette Reference

* **DEM (`≥50%` / Plurality):** `#08519c` / `#9ecae1` / `#1f77b4`
* **REP (`≥50%` / Plurality):** `#a50f15` / `#fc9272` / `#e31a1c` / `#d62728`
* **UNA (`≥50%` / Plurality):** `#525252` / `#cccccc` / `#7f7f7f`
* **Minor / Other Parties (`OTHER`):** `#33a02c`

