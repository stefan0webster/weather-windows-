"""
Download hourly ERA5 wave height and wind speed for each route point.

Source: ERA5 reanalysis (ECMWF / Copernicus), accessed through Open-Meteo:
  - waves: Marine API, model "era5_ocean" (0.5 deg grid)
  - wind:  Historical Weather API, model "era5" (0.25 deg grid)
Open-Meteo is free for non-commercial use and needs no API key.

Usage:
    pip install requests pandas
    python download_data.py

Writes data/<site>.csv with columns: time (UTC), hs_m, wind_ms
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from config import SITES, START_YEAR, END_YEAR

MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
CHUNK_YEARS = 5          # keep each request a manageable size
PAUSE_S = 3              # be polite to a free service
DATA_DIR = Path(__file__).parent / "data"


def get_json(url, params, tries=5):
    for attempt in range(tries):
        r = requests.get(url, params=params, timeout=120)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429:  # rate limited: back off and retry
            wait = 60 * (attempt + 1)
            print(f"    rate limited, waiting {wait} s")
            time.sleep(wait)
            continue
        sys.exit(f"Request failed ({r.status_code}): {r.text[:300]}")
    sys.exit("Gave up after repeated rate limiting; try again tomorrow.")


def fetch(url, lat, lon, variable, model, extra=None):
    frames = []
    for y0 in range(START_YEAR, END_YEAR + 1, CHUNK_YEARS):
        y1 = min(y0 + CHUNK_YEARS - 1, END_YEAR)
        params = {
            "latitude": lat, "longitude": lon,
            "start_date": f"{y0}-01-01", "end_date": f"{y1}-12-31",
            "hourly": variable, "models": model, "timezone": "GMT",
            **(extra or {}),
        }
        print(f"    {variable} {y0}-{y1}")
        js = get_json(url, params)
        h = js.get("hourly", {})
        if variable not in h:
            sys.exit(f"No '{variable}' in response: {str(js)[:300]}")
        frames.append(pd.DataFrame({"time": pd.to_datetime(h["time"]), variable: h[variable]}))
        time.sleep(PAUSE_S)
    return pd.concat(frames, ignore_index=True), js.get("latitude"), js.get("longitude")


def main():
    DATA_DIR.mkdir(exist_ok=True)
    for name, s in SITES.items():
        print(f"{name}: {s['label']} ({s['lat']}, {s['lon']})")
        waves, wlat, wlon = fetch(MARINE_URL, s["lat"], s["lon"], "wave_height", "era5_ocean")
        wind, alat, alon = fetch(ARCHIVE_URL, s["lat"], s["lon"], "wind_speed_10m", "era5",
                                 extra={"wind_speed_unit": "ms"})  # default unit is km/h
        df = (waves.merge(wind, on="time", how="outer")
                   .rename(columns={"wave_height": "hs_m", "wind_speed_10m": "wind_ms"})
                   .sort_values("time"))
        missing = df["hs_m"].isna().mean()
        print(f"    grid cell used: waves ({wlat}, {wlon}), wind ({alat}, {alon}); "
              f"{len(df):,} hours, {missing:.1%} missing wave values")
        if missing > 0.2:
            print("    WARNING: many missing wave values - this grid cell may be "
                  "land-masked. Move the point further offshore in config.py.")
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)
    print(f"Done. Files are in {DATA_DIR}")


if __name__ == "__main__":
    main()
