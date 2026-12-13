# Spittal–Peterhead subsea cable: installation weather-window model

**Question.** When should the marine lay campaign for the 166 km Spittal–Peterhead HVDC link start to keep weather delay low, and how much delay should a plan allow for?

**Context.** SSEN Transmission's Spittal–Peterhead link is a 2 GW, 525 kV bipole running from Sinclair's Bay (Caithness) to Rattray Head (Aberdeenshire). The subsea section carries two HVDC cables, a fibre-optic cable and a dedicated metallic return. Marine cable installation is planned for 2027–2028. The landfall drilled ducts exit at about 10 m water depth, and water depths along the route reach about 106 m. *(Sources 1–2.)*

## Method

1. **Data.** ERA5 reanalysis, hourly, 1995–2024 (30 years): significant wave height Hs (ERA5-Ocean, 0.5° grid) and 10 m wind speed (ERA5, 0.25° grid). Three points along the route: off Sinclair's Bay, outer Moray Firth and off Rattray Head. *(Sources 9–10.)*
2. **Operations as DNV weather-restricted operations.** Each operation has a reference period TR = duration + contingency. Its operational limit is OP_lim = α × the design Hs limit, where α (the alpha factor) allows for forecast error. An operation may start only if Hs ≤ OP_lim and wind ≤ its limit for the whole TR. The hindcast stands in for the forecast. *(Sources 6–7.)*
3. **Campaign.** In order:
   1. Pull-in at Sinclair's Bay.
   2. Surface lay in 12-hour legs.
   3. An offshore joint at km 83.
   4. Further lay legs.
   5. Pull-in at Rattray Head.

   Each step uses the data point for its section of route.
4. **Simulation.** The campaign is stepped through the hindcast, starting on the 1st of every month in each of the 30 years. The time to completion is recorded, and P50 and P90 are reported for each start month.
5. **Sensitivity.** The simulation is repeated with each assumption varied, to see whether the best start month still holds.

## Assumptions

| Parameter | Value | Basis |
|---|---|---|
| Lay leg: design Hs / wind | 2.5 m / 15 m/s | Max waves for laying are around 2–2.5 m Hs (3) |
| Lay leg: duration / TR | 12 h / 24 h | DNV default TR = 2 × duration (7) |
| Offshore joint: design Hs | 2.5 m | 2.5 m for a default vessel; ≤ 2 m conservative (4) |
| Offshore joint: duration / TR | 48 h / 72 h | Held at the 72 h limit of forecast-based operations (6) |
| Pull-in: design Hs | 2.0 m | **Assumption.** No public source for this route; tested at 1.5 and 2.5 m |
| Wind limit | 15 m/s | Jointing possible up to 15 m/s (5) |
| Lay rate | 0.5 km/h | **Assumption.** Below the 1–2 km/h best rates of modern vessels (8); tested at 0.25 and 1.0 |
| Joint position | km 83 | **Assumption.** Tested without a joint |
| Alpha factors | DNV (2011) table | As reproduced in (7). The current DNV-ST-N001 tables differ, so check before quoting |

All values are in `config.py`.

## Results

*Run `python analysis.py` on the downloaded data; the outputs go to `results/`.*

- `results/summary.md`: headline numbers and the sensitivity check
- `results/fig_window_probability.png`: how often each operation has a workable window, by month
- `results/fig_campaign_duration.png`: P50/P90 campaign duration by start month
- CSV tables for every figure, plus `campaign_runs.csv` (one row per year and start month)

## Limitations

- **Hindcast as forecast.** The model assumes the forecast matches what happened, and the alpha factor is the only allowance for forecast error.
- **Coarse wave data.** ERA5 waves are on a ~50 km grid. The data points sit offshore of the landfalls, so the waves used for the pull-ins are probably larger than at 10 m depth, which makes the pull-in results conservative. The data has not been checked against a measured buoy record.
- **Simplified limits.** Only Hs and mean wind are used. Real limits come from vessel-specific motion analysis and also depend on wave period, wave direction and tidal current.
- **Simplified campaign.**
  - The model has one vessel, no breakdowns, and no mobilisation, transit or reloading trips.
  - Route clearance, burial and rock placement are not modelled.
  - A campaign that misses the summer waits on site; in practice the vessel would demobilise. Long durations mean "don't start then", not a realistic plan.

## Run it

```
pip install -r requirements.txt
python download_data.py   # 36 requests to Open-Meteo, a few minutes
python analysis.py
```

## Sources

1. SSEN Transmission, Spittal to Peterhead Subsea Cable Link (project page). https://www.ssen-transmission.co.uk/link/b72d278f0b6f4ab9a2a123bdcd88a28c.aspx
2. SSEN Transmission (2024), Spittal–Peterhead HVDC Link: Subsea Cable Pre-Application Consultation booklet. https://ssen-transmission.co.uk/globalassets/projects/spittal-to-peterhead/pac-1-documents/spittal--peterhead-hvdc-marine-cable-consultation-booklet.pdf
3. Land and Sea Cables for LCC and VSC HVDC Projects, Springer reference chapter. https://link.springer.com/rwe/10.1007/978-3-030-71619-6_22-1
4. Design and installation of high voltage cables at sea, WIT Press. https://www.witpress.com/elibrary/eq-volumes/3/3/2336
5. NorNed HVDC cable project, RAM study phase 2. https://citeseerx.ist.psu.edu/viewdoc/download?doi=10.1.1.134.2743&rep=rep1&type=pdf
6. DNV-ST-N001 Marine operations and marine warranty (summary). https://nodynamics.com/knowledge-hub/dnv-st-n001-marine-operations/
7. Weather window (DNV planning method and alpha-factor table). https://en.wikipedia.org/wiki/Weather_window
8. Thunder Said Energy, cable installation vessels: costs and operating parameters. https://thundersaidenergy.com/downloads/cable-installation-vessels-costs-and-operating-parameters/
9. Hersbach, H. et al. (2020) The ERA5 global reanalysis. *Q. J. R. Meteorol. Soc.* 146, 1999–2049.
10. Open-Meteo Marine API (ERA5-Ocean) and Historical Weather API (ERA5). https://open-meteo.com/en/docs/marine-weather-api
