# North Carolina Voter Registration Analysis (8M+ Row Statewide Dataset)

Spatial mapping, multi-dimensional demographic cross-analysis, and visualization pipeline for North Carolina's statewide voter registration file (`ncvoter_Statewide.txt`, 8M+ rows), built on **Linux Mint** using **Polars**, **GeoPandas**, **Pandas**, and **Matplotlib**.

---

## Repository Structure

```text
NC Election Data/
├── README.md                  # Project documentation & visual index
├── python_scripts/            # Data ingestion, spatial mapping, and chart scripts
├── output_images/             # Rendered 300-DPI PNG maps, charts, and tables
├── csv files/                 # Pre-aggregated county & demographic summary CSVs
├── output/                    # Cached GeoParquet & Parquet cubes for fast querying
└── data/                      # Local raw dataset directory (excluded via .gitignore)
```

---

## Data Sources & Performance Architecture

* **Raw Dataset (`data/ncvoter_Statewide.txt`):** Public statewide voter registration file from the [North Carolina State Board of Elections (NCSBE)](https://ncsbe.gov "NCSBE Voter Registration Data"). Filtered to Active (`A`) and Inactive (`I`) voters aged `18+` (reference year `2026`).
* **County Boundaries:** US Census Bureau 1:500k county cartographic boundary shapefile (`cb_2025_us_all_500k.zip`), filtered to North Carolina (`STATEFP == "37"`) and projected to **NC State Plane (`EPSG:2264`)**.
* **Out-of-Core Streaming:** Raw ingestion uses `polars.scan_csv(..., engine="streaming")` with `Categorical` schema overrides so 8M+ rows process cleanly within 16 GB RAM, caching lightweight `.parquet` and `.csv` summaries for sub-second plotting.

---

## Cached Datasets (`output/` & `csv files/`)

| File Path | Format | Description |
| :--- | :--- | :--- |
| `output/nc_counties_2264.parquet` | GeoParquet | NC's 100 county polygons pre-projected to `EPSG:2264`. |
| `output/nc_demographic_cube.parquet` | Parquet | Compact ~20k-row weighted cube grouped by `(birth_year, age, gender_code, race_code, party_group)` with `voter_count`. |
| `csv files/nc_party_registration_by_county.csv` | CSV | County-level totals and percentage shares (`DEM`, `REP`, `UNA`, `OTHER`) across all 100 counties. |
| `csv files/nc_plurality_majority_summary_2x3.csv` | CSV | 2×3 summary of leading-party voter totals in Majority (`≥50%`) vs. Plurality (`<50%`) counties. |
| `csv files/nc_race_sex_party_crosstab.csv` | CSV | Full statewide voter count and share cross-tabulation across every `Race × Sex × Party` combination. |

---

## Scripts & Visual Outputs

### 1. Spatial Maps & County Classification (`python_scripts/`)

| Script | Output Image | Summary |
| :--- | :--- | :--- |
| `plot_nc_plurality_majority_map.py` | `output_images/nc_plurality_majority_map.png` | Classifies all 100 counties into 6 categories (`DEM`, `REP`, or `UNA` leading; dark shade = `≥50%` Majority, light shade = `<50%` Plurality). |
| `plot_nc_margin_map.py` | `output_images/nc_partisan_margin_map.png` | Zero-centered diverging (`RdBu`) choropleth of `pct_DEM − pct_REP` spreads (`D+` / `R+`). |
| `plot_nc_top2_margin_map.py` | `output_images/nc_top2_margin_map.png` | Three-way margin map (`1st − 2nd` among `DEM`, `REP`, `UNA`) shaded by point lead. |
| `plot_nc_plurality_majority_with_tables.py` | `output_images/nc_plurality_majority_map_with_tables.png` | Combines the 6-category NC map with color-matched 2×3 voter-sum and county-count tables below. |
| `plot_nc_ternary.py` | `output_images/nc_party_ternary_plot.png` | Barycentric ternary plot of `(DEM, REP, UNA)` proportions across all 100 counties, sized by voter count. |

![NC 2x2 party percentage grid](output_images/nc_party_choropleth_grid.png)

![NC Libertarian and Green Parties map](output_images/nc_minor_parties_LIB_GRE_2x1.png)

![NC Median age of registered voter by county](output_images/nc_median_age_choropleth.png)

![NC Boxplot by median age](output_images/boxplot_by_median_age.png)

![NC plurality pie chart](output_images/nc_county_tier_pie_chart.png)

![NC Plurality vs Majority Map with Tables](output_images/nc_plurality_majority_map_with_tables_v2.png)

![NC Top 2 margin map](output_images/nc_top2_margin_map.png)

![NC Ternary plot](output_images/nc_party_ternary_plot.png)

---

### 2. County Tier & Party Composition Charts (`python_scripts/`)

| Script | Output Image | Summary |
| :--- | :--- | :--- |
| `plot_nc_category_party_bars.py` | `output_images/nc_category_party_grouped_bars.png` | Unstacked side-by-side bars comparing `DEM`, `REP`, `UNA`, and `OTHER` voters inside each of the 6 county categories. |
| `plot_nc_category_party_stacked_hbar.py` | `output_images/nc_category_party_stacked_hbar.png` | Horizontal stacked party composition across the 6 county categories with total callouts. |
| `plot_nc_party_bars_stacked_by_county_type.py` | `output_images/nc_party_bars_stacked_by_county_tier.png` | Horizontal party bars (`DEM`, `REP`, `UNA`, `OTHER`) stacked and shaded by the Majority/Plurality county tier where voters live. |
| `plot_nc_county_tier_pie.py` | `output_images/nc_county_tier_pie_chart.png` | 6-slice voter share pie chart matching the map palette with a bottom 2-column legend. |

---

### 3. Demographic Cross-Analysis: Age, Sex & Race (`python_scripts/`)

| Script | Output Image | Summary |
| :--- | :--- | :--- |
| `build_nc_demographic_cube.py` | *(builds `nc_demographic_cube.parquet`)* | Streams the raw 8M-row file once to extract and aggregate `status_cd`, `race_code`, `party_cd`, `gender_code`, and `birth_year`. |
| `plot_nc_party_by_age.py` | `output_images/nc_party_by_single_age_18_95plus.png` | Multi-line chart (`18` to `95+`) showing `DEM %`, `REP %`, `UNA %`, and `OTHER %` with linearly interpolated curve intersections. |
| `plot_nc_gender_age_party_with_tables.py` | `output_images/nc_gender_age_party_with_tables.png` | Side-by-side `Female` vs. `Male` age curves (`18` to `95+`) with numbered crossover markers and lookup tables underneath. |
| `plot_nc_race_sex_party_crosstab.py` | `output_images/nc_race_sex_party_crosstab.png` | 100% horizontal stacked bar chart paired with an exact voter-count cross-tabulation table underneath. |
| `plot_nc_race_sex_party_grouped_hbar.py` | `output_images/nc_race_sex_party_grouped_hbar.png` | Side-by-side horizontal bar chart comparing `DEM %`, `REP %`, `UNA %`, and `OTHER %` across major `Race × Sex` subgroups. |

![NC Gender x Age x Party Curves](output_images/nc_gender_age_party_with_tables.png)

![NC Race x Sex x Party Grouped Bars](output_images/nc_race_sex_party_grouped_hbar.png)

---

## Color Palette Reference

* **DEM Majority (`≥50%`):** `#08519c` | **DEM Plurality / Line:** `#9ecae1` / `#1f78b4`
* **REP Majority (`≥50%`):** `#a50f15` | **REP Plurality / Line:** `#fc9272` / `#e31a1c`
* **UNA Majority (`≥50%`):** `#525252` | **UNA Plurality / Line:** `#cccccc` / `#636363`
* **Minor / Other Parties (`OTHER`):** `#33a02c`
