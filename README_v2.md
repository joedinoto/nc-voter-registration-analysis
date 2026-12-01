# North Carolina Voter Registration Analysis (2004–2026 Historical Trends & 8M+ Row Statewide Snapshot)

Spatial mapping, 22-year longitudinal trend analysis (`2004`–`2026`), and multi-dimensional demographic cross-analysis for North Carolina's statewide voter registration data, built using **Polars**, **GeoPandas**, **Pandas**, and **Matplotlib**.

## 2004–2026 County Plurality Evolution (HD Video & Animation)

https://github.com

*(Animated GIF fallback:)*
![NC Dominant Party Evolution 2004-2026](https://github.com)

---

## Repository Structure & Data Architecture

* **Repository Layout:** Includes documentation (`README.md`, `fetch_nc_voters.md`), Python ingestion and plotting scripts (`python_scripts/`), high-resolution visual outputs (`output_png/`), summary tables (`output_csv/`), and county GeoParquet boundary files (`shapefiles/`).
* **Data Sources:** Integrates 1,100+ historical point-in-time snapshots (`2004`–`2026`) scraped from the NCSBE Voter Registration Statistics portal via custom scripts, paired with the active 8M+ row statewide voter file and Census 1:500k county cartographic boundaries pre-projected to NC State Plane (`EPSG:2264`).
* **Performance:** Utilizes out-of-core streaming via `polars.scan_csv(..., engine="streaming")` for efficient processing of large datasets.

---

## Key Visualizations & Analyses Included

* **Historical Time-Series & Spatial Evolution:** Features statewide party registration trend lines, county plurality shift maps (`2004` vs. `2026`), Unaffiliated voter growth choropleths, and 100-county trajectory spaghetti plots across party, gender, race, and Hispanic ethnicity.
* **2026 Statewide Cross-Analysis:** Covers plurality/majority county classifications (`DEM`, `REP`, `UNA`), partisan and top-2 margin maps, ternary barycentric plots, median age distributions, and multi-dimensional demographic cross-tabulations (Age × Sex × Race × Party).

*(For a complete index of all generated charts, summary CSVs, and color palette specifications, refer to the full repository documentation or output directories).*
