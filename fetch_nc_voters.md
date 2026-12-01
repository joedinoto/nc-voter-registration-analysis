# Lessons Learned & Technical Notes: Scraping North Carolina Voter Registration Statistics (`fetch_nc_voters.py`)

## Overview
Building a reliable Python pipeline on Linux Mint to collect historical North Carolina voter registration statistics (`2004`–`2026`) from the State Board of Elections portal (`vt.ncsbe.gov/RegStat`) involved several subtle web-scraping and data-engineering hurdles. Although the site visually presents a standard dropdown menu and data table in a browser, its underlying architecture relies on partial-view endpoints and client-side UI grids.

---

## Key Challenges & How They Were Overcome

### 1. JavaScript-Populated Date Dropdowns
* **The Challenge:** Fetching the main `/RegStat/` landing page with Python's `requests` library returns a static shell containing a *"You don't have javascript enabled"* notice and an empty date selector. Relying on regex extraction from the landing page HTML yields zero dates.
* **The Solution:** Inspecting the browser's Network tab (`Fetch/XHR`) when changing the **Year** dropdown revealed the backend partial-view handler:
  ```text
  /RegStat?handler=YearDropdownPartial&year=YYYY
  ```
  Looping through each year (`2004`–`2026`) against this endpoint returns clean `<option value="MM/DD/YYYY">` tags for every valid reporting date. Caching those results into `available_dates.txt` avoids repeating discovery queries on future runs.

### 2. Irregular Historical Reporting Schedules (2004–2008)
* **The Challenge:** Assuming a uniform weekly Saturday schedule (`freq="W-SAT"`) starting in January 2004 fails because early archive years only contain sparse point-in-time snapshots (2 dates in 2004, 1 in 2005, 2 in 2006, and 2 in 2007) before transitioning to weekly Saturday snapshots in 2008–2009.
* **The Solution:** Querying `YearDropdownPartial` per calendar year captures the exact historical dates without wasting requests on nonexistent Saturday snapshots or misinterpreting empty early pages as broken parsers.

### 3. Clipboard & Environment URL Mangling
* **The Challenge:** Copying and pasting full URL strings between chat interfaces, browsers, and local IDEs (such as Spyder) stripped subdomains and path separators—turning `vt.ncsbe.gov/RegStat/Results` into `ncsbe.govresults` (causing DNS `NameResolutionError` failures) or redirecting silently to the main `ncsbe.gov` Drupal homepage.
* **The Solution:** Constructing the base host and endpoint paths via string concatenation in Python:
  ```python
  HOST = "https://" + "vt." + "ncsbe.gov"
  YEAR_PARTIAL_URL = HOST + "/RegStat"
  RESULTS_URL = HOST + "/RegStat/Results"
  ```
  This keeps the subdomain and route intact regardless of clipboard or browser auto-formatting behavior.

### 4. Telerik Kendo UI Grid JSON vs. HTML `<table>` Tags
* **The Challenge:** Calling `pandas.read_html()` on the downloaded `/RegStat/Results?date=YYYY-MM-DD` pages raised `ValueError: No tables found`, even though the full 71 KB response contained the word `"Democratic"` and all 100 county names. The page uses a **Telerik Kendo UI Grid** that renders table cells dynamically in the browser from a JSON payload embedded inside an inline `<script>` tag.
* **The Solution:** Instead of HTML table parsing or spinning up a headless browser, the script locates the `"Data":[` marker inside the raw HTML text and uses Python's built-in `json.JSONDecoder().raw_decode()` to extract the structured list of county dictionaries directly.

### 5. Schema Differences Between Display Headers and JSON Keys
* **The Challenge:** Visual column headers displayed in the browser (`County`, `Democratic`, `Republican`, `Libertarian`) do not match the underlying JSON object keys. In addition, third-party columns vary across two decades of ballot-access changes.
* **The Solution:** Mapping human-readable output columns explicitly to the exact JSON field names (`CountyName`, `Democrats`, `Republicans`, `Unaffiliated`, `Libertarians`, `Green`, `NoLabels`, `Constitution`, `JusticeForAll`, `WeThePeople`) and defaulting missing historical party keys to `0.0%`.

### 6. Avoiding Double-Counting & Respecting Server Rate Limits
* **The Challenge:** Summing all rows in a snapshot risks doubling statewide totals if a `Statewide Total` summary row is included in the array. Furthermore, downloading 1,100+ snapshots without pacing risks triggering HTTP `429` or `503` rate limits.
* **The Solution:**
  * **Row Filtering:** Excluding any record where `CountyName` contains `"TOTAL"` before summing across North Carolina's 100 counties.
  * **Polite Request Pacing:** Reusing a single `requests.Session()`, sleeping a randomized `1.5–2.5` seconds between network fetches, and implementing backoff retries for `429`/`503` responses.
  * **Local HTML Caching:** Saving every raw response to `cache/YYYY-MM-DD.html` before parsing so interrupted runs resume immediately and downstream analysis or chart styling can iterate offline in seconds.
