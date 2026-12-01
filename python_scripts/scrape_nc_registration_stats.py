#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import json
import time
import random
from pathlib import Path
import requests
import pandas as pd
import matplotlib.pyplot as plt

# Resolve project root automatically (one level up from python_scripts/)
BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache_html_voter_reg"
DATA_DIR = BASE_DIR / "data"
CSV_DIR = BASE_DIR / "output_csv"
PNG_DIR = BASE_DIR / "output_png"

for folder in (CACHE_DIR, DATA_DIR, CSV_DIR, PNG_DIR):
    folder.mkdir(parents=True, exist_ok=True)

DATES_CACHE = DATA_DIR / "available_dates.txt"
CSV_OUTPUT = CSV_DIR / "nc_voter_registration_percentages.csv"
PLOT_OUTPUT = PNG_DIR / "nc_party_registration_trends.png"

HOST = "https://" + "vt." + "ncsbe.gov"
YEAR_PARTIAL_URL = HOST + "/RegStat"
RESULTS_URL = HOST + "/RegStat/Results"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
})


def get_all_available_dates(start_year: int = 2004, end_year: int = 2026) -> pd.DatetimeIndex:
    """Queries the YearDropdownPartial handler for each year to get exact snapshot dates."""
    if DATES_CACHE.exists():
        print(f"Loading cached date list from {DATES_CACHE}...")
        raw_dates = [line.strip() for line in DATES_CACHE.read_text(encoding="utf-8").splitlines() if line.strip()]
        return pd.to_datetime(raw_dates, format="%Y-%m-%d").sort_values()

    print(f"Fetching exact available dates for years {start_year}–{end_year}...")
    all_raw_dates = set()

    for year in range(start_year, end_year + 1):
        try:
            resp = session.get(
                YEAR_PARTIAL_URL,
                params={"handler": "YearDropdownPartial", "year": year},
                timeout=20
            )
            if resp.status_code == 200:
                found = re.findall(r'value="(\d{2}/\d{2}/\d{4})"', resp.text)
                all_raw_dates.update(found)
                print(f"  {year}: found {len(found)} dates")
            else:
                print(f"  {year}: HTTP {resp.status_code}")
            time.sleep(random.uniform(0.5, 1.0))
        except requests.RequestException as e:
            print(f"  {year}: error fetching dates ({e})")

    dates = pd.to_datetime(list(all_raw_dates), format="%m/%d/%Y").sort_values()

    with DATES_CACHE.open("w", encoding="utf-8") as f:
        for dt in dates:
            f.write(dt.strftime("%Y-%m-%d") + "\n")

    return dates


def fetch_date_html(date_str: str) -> str | None:
    """Fetches HTML for a given YYYY-MM-DD date, using local cache if available."""
    cache_path = CACHE_DIR / f"{date_str}.html"
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")

    for attempt in range(3):
        try:
            resp = session.get(RESULTS_URL, params={"date": date_str}, timeout=20)
            if resp.status_code == 200:
                cache_path.write_text(resp.text, encoding="utf-8")
                time.sleep(random.uniform(1.5, 2.5))  # Polite randomized delay
                return resp.text
            elif resp.status_code in (429, 503):
                wait = 30 * (attempt + 1)
                print(f"Rate limited on {date_str}; sleeping {wait}s...")
                time.sleep(wait)
            else:
                print(f"HTTP {resp.status_code} for {date_str}; skipping.")
                return None
        except requests.RequestException as e:
            print(f"Network error on {date_str} (attempt {attempt + 1}/3): {e}")
            time.sleep(5 * (attempt + 1))

    return None


def extract_kendo_data(html_text: str) -> pd.DataFrame | None:
    """Extracts the embedded Kendo Grid JSON array ('Data':[...]) from the HTML."""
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
    dates = get_all_available_dates(2004, 2026)

    if dates.empty:
        print("No dates found. Exiting.")
        return

    print(f"\nProcessing {len(dates)} dates from {dates.min().date()} to {dates.max().date()}.")

    records = []
    party_fields = {
        "Democratic": "Democrats",
        "Republican": "Republicans",
        "Unaffiliated": "Unaffiliated",
        "Libertarian": "Libertarians",
        "Green": "Green",
        "No Labels": "NoLabels",
        "Constitution": "Constitution",
        "Justice For All": "JusticeForAll",
        "We The People": "WeThePeople",
    }

    for i, dt in enumerate(dates, start=1):
        date_str = dt.strftime("%Y-%m-%d")
        was_cached = (CACHE_DIR / f"{date_str}.html").exists()

        html_text = fetch_date_html(date_str)
        if not html_text:
            continue

        try:
            df = extract_kendo_data(html_text)
            if df is None or df.empty:
                print(f"[{i}/{len(dates)}] No embedded JSON data found for {date_str}")
                continue

            if "CountyName" in df.columns:
                df = df[~df["CountyName"].astype(str).str.upper().str.contains("TOTAL")]

            total_voters = pd.to_numeric(df["Total"], errors="coerce").sum()
            if pd.isna(total_voters) or total_voters == 0:
                continue

            row = {"Date": dt, "Total_Voters": int(total_voters)}
            for label, json_key in party_fields.items():
                if json_key in df.columns:
                    count = pd.to_numeric(df[json_key], errors="coerce").sum()
                    row[label] = (count / total_voters) * 100
                else:
                    row[label] = 0.0

            records.append(row)
            status = "cached" if was_cached else "downloaded"
            print(f"[{i}/{len(dates)}] Processed {date_str} ({status}) - Total Voters: {int(total_voters):,}")

        except Exception as e:
            print(f"[{i}/{len(dates)}] Error parsing {date_str}: {e}")

    if not records:
        print("No valid records were parsed.")
        return

    history_df = pd.DataFrame(records).set_index("Date")
    history_df.to_csv(CSV_OUTPUT)
    print(f"\nSaved dataset to {CSV_OUTPUT}")

    plt.figure(figsize=(12, 6))
    colors = {
        "Democratic": "#1f77b4",
        "Republican": "#d62728",
        "Unaffiliated": "#2ca02c",
    }

    for party, color in colors.items():
        if party in history_df.columns:
            plt.plot(history_df.index, history_df[party], label=party, color=color, linewidth=2)

    plt.title("North Carolina Voter Registration Share by Party Over Time")
    plt.xlabel("Date")
    plt.ylabel("Percentage of Registered Voters (%)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()
    plt.savefig(PLOT_OUTPUT, dpi=300)
    print(f"Saved chart to {PLOT_OUTPUT}")
    plt.show()


if __name__ == "__main__":
    main()
