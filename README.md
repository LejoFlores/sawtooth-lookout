<img src="static/logo.svg" alt="" width="72" align="right">

# Sawtooth Lookout

Week-2 snow-drought early warning for five Idaho river basins, from Boise State University.

> **Experimental research product. Not an official forecast.** For official forecasts and warnings, see the
> [National Weather Service](https://www.weather.gov/). Provided as is, without warranty of any kind.

**Live page:** https://lejoflores.github.io/sawtooth-lookout/ · **Alerts:** issues labeled
[`early-warning`](../../issues?q=label%3Aearly-warning)

Every day Sawtooth Lookout reads the newest GEFS and ECMWF ensemble forecasts. It asks whether **week 2** (days 8-14)
is likely to land in the basin's warmest-and-driest ("snow eater"), driest or coldest-and-wettest 10%. Basins: SF
Payette at Lowman, Weiser near Weiser, Boise above Lucky Peak, Big Wood at Hailey, and Snake above Heise.

## Method

1. Take the newest 00 UTC start that GEFS (31 members, via [dynamical.org](https://dynamical.org)) has through day
   21. Add ECMWF ENS (50 members, from the dynamical.org archive, falling back to ECMWF open data on AWS) for the same start when it is available; it goes to day 15.
2. Compute basin-area-weighted week-2 mean 2 m temperature and total precipitation for each member.
3. Rank each member within its own model's reforecast climate (GEFSv12 2000-2019; ECMWF CY49R1 2006-2025), using
   starts within 21 days of the date. The warm-dry index is z(T) − z(√P) and the
   warm-wet (rain-on-snow) index is z(T) + z(√P).
4. Compute the share of members beyond the 10th/90th percentile, with GEFS and ECMWF weighted half each.
5. Turn the share into odds with a logistic calibration per event and season, fit to the hindcast
   (`static/calibration.csv`).
6. From November through February, when the odds of warm-dry, dry, warm-wet or cold-wet reach 15%, open an alert issue. While
   the alarm holds, the issue gets a daily comment; it closes when the alarm clears.

Days 8-21 from GEFS alone are shown as a heads-up and never alert.

The landing page has a map of Idaho with each forecast basin shaded by its alert level; click a basin for its own
page with the odds trend and the member-by-member table. Sixty other water-supply HUC8 basins
(those above NRCS water supply forecast points, with SNOTEL sites; `scripts/build_huc8.py`) are shaded by their odds
on hover. Click one for its own page (`huc8/?b=<HUC8>`, built by `ews/unitpage.py`): odds, the members in their model climate, the odds trend and the member-by-member table, filled in from a small JSON per basin so the landing page stays as it is. They are experimental and open no alerts. Their odds are calibrated, pooled over the HUC8s, against PRISM
basin means, and the hover shows each basin's past detection skill (ROC area; `static/huc8_scores.csv`). In the
Nov-Feb hindcast the pooled week-2 ROC is 0.80 warm-dry, 0.78 dry, 0.77 cold-wet and 0.71 warm-wet. Two HUC8s mostly
in Canada (17010104, 17010105) have no PRISM truth and use the pooled calibration without a skill figure; three
(17010101, 17010103, 17010216) are scored on their US part only. The remaining Idaho HUC8s are greyed out.
The page also shows how the odds have moved over the last 7 runs, and it calls out alert-level crossings and steady
rises. Alert issue comments say how today's odds compare with the previous run. Every day's page is kept under
`YYYYMMDD/` and listed in `archive.html`. To backfill past starts, run the workflow with mode `backfill` and init
`YYYY-MM-DD..YYYY-MM-DD`.

## West-wide view

`products/west/` holds the same week-2 signals for 68 USGS HUC4 subregions across the western US, as a map only: it
opens no alert issues. It is coarser than the Idaho basins by design. The reforecast climate comes from a 1.5 degree
box archive, so the live GEFS field is box-averaged the same way and the live ECMWF field is sampled at the 1.5 degree
nodes before the subregion mean. One logistic calibration per signal and season is pooled over all subregions, with
CPC gauge precipitation and station temperature as truth. Week-2 hindcast, November to February, GEFS and ECMWF,
all subregions pooled: ROC area 0.77 cold-wet, 0.74 warm-dry, 0.72 warm-wet, 0.64 dry. Warm-dry detection is best in
California and the Southwest and weakest in the northern interior. Static files: `scripts/build_west.py`
(`static/*west*`, `static/map/west_huc4.geojson`); live step: `ews/west.py`, called from `ews/run_daily.py`, which
never lets a West failure block the Idaho products.

## Skill

Hindcast, Nov-Feb, GEFS+ECMWF reforecasts, 15 winters, leave-one-winter-out calibration (`static/hindcast_scores.csv`):

| Event | ROC | Brier skill | Alerts / winter / basin | Alerts right | Events caught | Base rate |
|---|---|---|---|---|---|---|
| Warm-dry | 0.83 | +0.12 | 2.6 | 28% | 51% | 9% |
| Dry | 0.78 | +0.11 | 3.0 | 24% | 49% | 9% |
| Warm-wet | 0.69 | +0.08 | 3.7 | 22% | 48% | 11% |
| Cold-wet | 0.79 | +0.17 | 5.0 | 29% | 71% | 13% |

Warm-wet is weaker in winter but stronger in March-April (ROC 0.76, Brier skill +0.17, right 30% against a 16%
base rate), when rain-on-snow matters most. Alerts currently run November through February only.

Replay of the real-time forecasts against PRISM (`scripts/replay.py`):
- **GEFS alone, WY2021-2026:** ROC 0.85 for warm-dry, 0.80 for dry and 0.88 for cold-wet
  (warm-wet not yet replayed).
- **GEFS+ECMWF, WY2025-2026:** ROC 0.79, 0.75 and 0.88.

Read these as rough guides. Tail events are rare, so the samples are small.

## Water supply context

Dry and warm-dry alert issues, and the basin page while such an alert is on, carry a short note on what these alarms
have meant for the seasonal water supply outlook. It comes from a hindcast that joins this site's week-2 alarms
(`static/hindcast_issues.csv`) to a simple statistical forecast of April to July streamflow volume at each basin's
gauge: the first principal component of SNOTEL snow water equivalent and water-year precipitation, regressed on NRCS
adjusted volume and refitted without the test year. The question asked: when an alarm was on, how did the forecast
made at the end of the alarm week differ from the one expected with ordinary weather?

November to February starts, odds at the 15% alert level for dry or warm-dry (`static/water_supply.csv`):

| Alarm odds from | Winters | Alarm cases | Mean shift in the next forecast | Lower than expected |
|---|---|---|---|---|
| GEFS alone | 2000-2019 | 58 in 12 winters | -7.2% of average volume (90% range -9.5 to -3.9) | 86% of cases |
| GEFS and ECMWF | 2006-2019 | 43 in 8 winters | -5.8% (-8.8 to -2.3) | 79% of cases |

Without an alarm the same forecast came in 2 to 3% higher than expected on average. The note quotes the span between
the two rows, the middle half of the cases (3 to 11% lower) and the basin's share in thousand acre-feet (average
volume 1991-2026: Boise 1,202, Snake above Heise 3,193, SF Payette 400, Weiser 358, Big Wood 224).

Read it narrowly:

- It is about the next forecast update, two weeks after the alarm. The season's final volume showed no clear
  difference after an alarm.
- It covers alarm weeks ending from late December to early March, with three target dates a winter (the 1st of
  January, February and March), so the note appears only for starts from 10 December to 1 March.
- The volume forecast is a stand-in built for this test, not an NRCS or River Forecast Center forecast.
- Cold-wet and warm-wet alarms get no note: their effect on the next forecast was small or unclear (+4.5% and +2%).

The analysis code lives in the project's research repository, which is not public yet.

## Repository

| Path | What |
|---|---|
| `ews/run_daily.py` | Daily run: `YYYYMMDD/` (alarms.json, page, figure), `latest.json`, `history.csv`, `index.html`, `archive.html` |
| `ews/notify.py` | Opens, comments on and closes alert issues |
| `ews/sources.py` | GEFS and ECMWF readers (dynamical.org Zarr; ECMWF open data GRIB byte ranges as fallback) |
| `ews/page.py` | The web pages: map landing page, basin pages with Swain-style member tables, archive |
| `scripts/build_map.py` | Builds the map layers in `static/map/` from USGS WBD and us-atlas |
| `vendor/leaflet/` | Leaflet 1.9.4 (BSD-2-Clause), served with the site |
| `static/` | Basin polygons, grid weights, reforecast climates, calibration, PRISM basin means, water supply note numbers |
| `scripts/replay.py` | Replays past real-time forecasts and scores them against PRISM |
| `scripts/build_static.py` | Rebuilds `static/` from reforecast basin extracts (not included) |
| `.github/workflows/lookout.yml` | Runs daily at 18:30 UTC; commits to the `products` branch and deploys the site |

To run locally: `pip install -r requirements.txt`, then `python -m ews.run_daily [--init YYYY-MM-DD] [--no-ecmwf]`.
Products go to `products/` or to `$EWS_PRODUCTS`.

## Caveats

- The live ensembles (31 and 50 members) are larger than the reforecasts (11 and 10), so the odds may be slightly
  cautious.
- The live ECMWF cycle is newer than the reforecast climate.
- Alerts are tuned for November through February. Odds in other months are shown for reference only.

## Data and credits

- NOAA Global Ensemble Forecast System (GEFS) and GEFSv12 reforecasts, via dynamical.org and NOAA Open Data
  Dissemination.
- ECMWF open data, © ECMWF, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), reduced here to basin
  statistics. ECMWF does not endorse this product.
- PRISM Climate Group, Oregon State University, https://prism.oregonstate.edu.
- Basin boundaries: USGS Watershed Boundary Dataset (HUC12s upstream of the USGS gauges; HUC8s on the map).
- State outline: US Census cartographic boundaries via us-atlas. Basemaps: USGS The National Map (shaded relief by default; topographic, imagery and hydrography on the layers button). Optional live radar overlay: NEXRAD composite tiles from the Iowa Environmental Mesonet.

## License and citation

Code: [Apache License 2.0](LICENSE); see [NOTICE](NOTICE). Forecast products (pages, figures, data files):
[CC BY 4.0](LICENSE-products.md). Please cite with [CITATION.cff](CITATION.cff).
© 2026 Lejo Flores and Boise State University.
