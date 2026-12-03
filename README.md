# japan-sunshine-crashes

Data and code for the manuscript "Longer sunshine duration is associated with more road traffic injury crashes in Japan" (Daisuke Matsushita, Osaka Metropolitan University).

The repository holds the station-day and station-hour datasets and the code for data retrieval, aggregation of the traffic volume data, analysis and figures. Japanese summary: [README_ja.md](README_ja.md).

## Summary

- 793,011 police-recorded injury crashes in Japan during May–September 2019–2025 were linked to 686 weather stations in a time-stratified case-crossover analysis.
- Days with ≥11 h of sunshine had 23% more crashes than days with <1 h (rate ratio 1.23, 95% confidence interval 1.21–1.25).
- A prespecified October analysis replicated the association (1.024 per additional hour on days with sunshine, 1.022–1.027).
- Within days at 40 stations in July–August, hours with 60 min of sunshine had 14.4% more crashes than hours with <30 min after adjustment for observed hourly traffic volume, temperature, precipitation and station-specific hourly patterns by weekday (1.144, 1.114–1.174).
- For daily maximum temperature (35.0 versus 27.4 °C on the crash day and the preceding day), the rate ratio fell from 1.099 to 0.998 after adjustment for sunshine duration.

<p align="center"><img src="docs/images/map_crashes_sunshine.png" width="920" alt="Two maps of Japan with the weather stations as circles. Circle area shows the number of injury crashes. In map a, color shows the increase in crashes per additional hour of sunshine in the prefecture of the station. In map b, color shows the mean daily sunshine duration at the station"></p>

*Weather stations with one or more assigned injury crashes in May–September 2019–2025 (686 stations). Circle area: number of injury crashes. **a**, Color: how many more crashes occurred per additional hour of daily sunshine duration, estimated for the prefecture of the station with the model of the main analysis (46 prefectures, 0.9% to 3.0%; 1.7% for the whole country). **b**, Color: mean daily sunshine duration at the station in May–September 2019–2025 (4.3 to 7.0 h; 5.8 h over all station-days). Interactive map with crashes involving bicycles and motorcycles, the mean daily sunshine duration of each station and the values of each station: https://m138.github.io/japan-sunshine-crashes/ . Nagano has no station at an elevation of 300 m or lower. The estimates by prefecture are not reported in the manuscript. The insets show Okinawa Island. Map lines delineate study areas and do not necessarily depict accepted national boundaries. Made by `code/41_readme_map.py`.*

## Archived versions

| Record | DOI | License |
|---|---|---|
| Datasets (`data/`) | https://doi.org/10.5281/zenodo.24773500 | CC BY 4.0 |
| Code (this repository, v1.0.0) | https://doi.org/10.5281/zenodo.24773529 | MIT |

## Contents

| Path | Content |
|---|---|
| `data/station_day.csv.gz` | Station-day dataset (1,957,363 rows): daily weather, numbers of injury crashes and daily traffic volume |
| `data/station_hour.csv.gz` | Station-hour dataset (225,045 rows): 40 meteorological observatories, July–August, hours 06–18 |
| `data/stations.csv` | The 769 weather stations in the datasets |
| `code/10_daily_analysis.py` | Daily analysis of May–September (Results, first section; Fig. 1; Supplementary Table 1) |
| `code/11_monthly_analysis.py` | October validation and analysis by month (Results, second section; Fig. 2; Supplementary Fig. 1; Supplementary Table 3) |
| `code/12_temperature_analysis.py` | Temperature metrics with and without adjustment for sunshine duration (Results, fourth section; Fig. 4; Supplementary Table 2) |
| `code/20_hourly_analysis.py` | Hourly analysis within the same station and day (Results, third section; Fig. 3) |
| `code/21_hourly_bootstrap.py` | Cluster bootstrap for the hourly models |
| `code/30_figures.py` | Figures 1–4 and Supplementary Fig. 1 |
| `code/40_prefecture_analysis.py` | Rate ratio per 1 h of sunshine by prefecture of the weather station, and the data of the maps (not reported in the manuscript) |
| `code/41_readme_map.py` | Maps of this README |
| `docs/` | Interactive map (`index.html`, `map_data.json`, `land.geojson`) and the maps of this README |
| `code/common.py`, `code/hourly_common.py` | Conditional Poisson regression, spline basis, covariates and model functions |
| `code/build/` | Retrieval of the source data and construction of the two datasets (steps 00–07) |
| `results/` | Output of the analysis scripts (CSV) |
| `results/bootstrap/` | Bootstrap replicates used for the confidence intervals of the hourly models |
| `figures/` | Output of `30_figures.py` (PDF and PNG) |
| `run_all.sh` | Runs the analysis scripts and the figure script |
| `requirements.txt` | Versions of the Python packages used |

## How to run

Python 3.13 with the packages in `requirements.txt` was used (`pyarrow` and `lxml` are needed only for the scripts in `code/build/`).

```
pip install -r requirements.txt
sh run_all.sh
```

`run_all.sh` reads only the files in `data/` and `results/bootstrap/`. It takes about 4 min on four cores and needs about 5 GB of memory. The files in `results/` and `figures/` are written again.

The conditional Poisson regression is implemented in `code/common.py` (`cpois`). Within each stratum the counts are multinomial given the stratum total, so the stratum intercepts are not estimated. Standard errors are cluster-robust with the forecast regions of the Japan Meteorological Agency (JMA) as clusters.

### Bootstrap

The confidence intervals of the hourly models with station × day of the week × hour fixed effects are percentile intervals from a cluster bootstrap of the 34 forecast regions. The replicates were computed in parallel runs, each with its own seed. A run with a given seed always gives the same sequence of replicates, so every file in `results/bootstrap/` can be computed again:

```
cd code
python3 21_hourly_bootstrap.py run <model> <seed> <replicates>
python3 21_hourly_bootstrap.py summarize
```

| Model | Meaning | Seeds (replicates) | Total |
|---|---|---|---|
| `all` | All injury crashes, traffic volume as offset (main model) | 1 (50), 2 (50), 3 (75), 4 (75), 5 (50), 6 (50), 7 (825), 8 (825) | 2,000 |
| `four_wheel_collision` | Collisions between four-wheeled vehicles, traffic volume as offset | 21 (225), 22 (225), 23 (200), 24 (225), 31–34 (100 each), 51–53 (200 each), 54 (125) | 2,000 |
| `all_no_volume` | All injury crashes, without traffic volume | 61–64 (250 each) | 1,000 |
| `evening` | Interaction between full sunshine and 16:00–18:59 | 11–14 (125 each) | 500 |

One replicate takes 10–20 s on one core. `summarize` reads the files in the order of the seeds and also reports the interval from the first 1,000 replicates.

## Variables

### data/station_day.csv.gz

One row per station and day. The data were retrieved and analyzed period by period, and the column `period` gives the period: `apr_sep` (April–September; the main analysis uses May–September), `oct` (October), and `nov`, `dec`, `jan`, `feb`, `mar` (one month each). Years are 2019–2025.

A station is eligible in a year when at least 90% of its daily maximum and minimum temperatures are available in the months of the period. Each crash was assigned to the nearest eligible station of that year. The rows of a period are the station-days of the eligible station-years. Each station-day appears in one period only.

| Column | Content |
|---|---|
| `period` | See above |
| `station_id` | `s` + station number for meteorological observatories and special automated weather stations, `a` + station number for AMeDAS stations |
| `station_type` | `observatory` or `amedas` |
| `forecast_region` | Number of the JMA forecast region (the cluster for standard errors) |
| `date` | Date (Japan Standard Time) |
| `tmax`, `tmean`, `tmin` | Daily maximum, mean and minimum temperature (°C). `tmean` is not included for November–March |
| `tmax_prev`, `tmean_prev`, `tmin_prev` | The same on the previous day. Missing on 1 April, because the weather table of the period starts on that day |
| `precip` | Daily precipitation (mm) |
| `sunshine` | Daily sunshine duration (h). At AMeDAS stations, measured by a sunshine recorder until 1 March 2021 and estimated by the JMA from meteorological satellite data from 2 March 2021 |
| `snowfall`, `snow_depth` | Daily snowfall and deepest snow depth (cm), November–March only. Missing at stations that do not observe snow |
| `public_holiday` | 1 on public holidays (as coded in the crash records) |
| `all` | Number of injury crashes |
| `fatal` | Crashes with one or more deaths within 24 h |
| `pedestrian` | Crashes of the type "person versus vehicle" |
| `bicycle` | Crashes in which either party was a bicycle |
| `motorcycle` | Crashes in which either party was a motorcycle or a moped |
| `four_wheel_collision` | Crashes in which both the primary and the secondary party were four-wheeled vehicles |
| `primary_65plus` | Crashes in which the primary party was aged 65 years or older |
| `h00_05`, `h06_09`, `h10_15`, `h16_19`, `h20_23` | Injury crashes by hour of occurrence (for example `h06_09` is 06:00–09:59) |
| `traffic_volume` | Sum of the daily vehicle counts of the valid detectors assigned to the station (May–September only) |
| `n_detectors` | Number of these detectors |

Empty cells are missing values. The main analysis uses the rows of May–September at the 686 stations with one or more assigned crashes in May–September, with `tmax`, `tmax_prev`, `precip` and `sunshine` available (729,342 station-days, 793,011 injury crashes).

### data/station_hour.csv.gz

One row per station, day and hour (hour `h` is h:00–h:59), for the hours with hourly weather data. The hourly analysis uses the 223,079 rows with `traffic_volume` above 0 (102,897 injury crashes).

| Column | Content |
|---|---|
| `station_id`, `forecast_region`, `date` | As above |
| `hour` | 6 to 18 |
| `sunshine` | Sunshine duration in the hour (h, 0 to 1) |
| `precip` | Precipitation in the hour (mm) |
| `temperature` | Mean of the temperatures on the hour at `h` and at `h + 1` (°C) |
| `all` | Number of injury crashes |
| `four_wheel_collision` | Collisions between four-wheeled vehicles |
| `traffic_volume` | Sum of the 5-min vehicle counts in the hour from the valid detectors in the second-order grid cells within 20 km of the observatory |
| `n_detectors` | Number of these detectors |

### data/stations.csv

`station_id`, `station_type`, `forecast_region`, `name_ja` (station name in Japanese), `latitude`, `longitude` (degrees) and `elevation_m`.

## Sources of the data

| Data | Source |
|---|---|
| Injury crashes | Traffic Accident Statistics open data (main records, 2019–2025), National Police Agency of Japan, https://www.npa.go.jp/publications/statistics/koutsuu/opendata/index_opendata.html |
| Daily and hourly weather | Past weather data search, Japan Meteorological Agency, https://www.data.jma.go.jp/stats/etrn/index.php |
| Traffic volume | Traffic count open data ("cross-section traffic volume information" for general roads; 5-min counts from detectors of the prefectural police), Japan Road Traffic Information Center (JARTIC), https://www.jartic.or.jp/service/opendata/ |

The traffic volume variables in the two datasets were made by the author by aggregating the "cross-section traffic volume information" for general roads published by JARTIC by weather station and day and by weather station and hour. Historical files were obtained from a third-party archive hosted by Compusophia.com (https://www.compusophia.com/en/notes/1). The datasets include the aggregate counts and the numbers of contributing detectors. The original 5-min files are not included.

本データセットの交通量変数は、公益財団法人日本道路交通情報センター（JARTIC）が公開した一般道路の「断面交通量情報」を著者が地点別・日別および地点別・時間別に集計して作成した。原出典：https://www.jartic.or.jp/service/opendata/

The crash records contain no names or other direct personal identifiers. The datasets hold only counts by station and day or hour.

## Construction of the datasets (code/build/)

These scripts download the source data and build the two datasets. They are not needed to reproduce the results from `data/`. Intermediate files are written to `work/`, which is not included because of its size (about 3 GB).

| Step | Script | Output |
|---|---|---|
| 00 | `00_fetch_station_list.py` | `jma_stations.csv` (included) |
| 01 | `01_fetch_weather_daily.py` | JMA pages of daily values, one per station, year and month |
| 02 | `02_parse_weather_daily.py` | Daily weather tables |
| 03 | `03_fetch_parse_weather_hourly.py` | Hourly weather table of the 40 observatories in `hourly_stations.csv` |
| 04 | `04_parse_crashes.py` | Crash table from the main record files of the National Police Agency |
| 05 | `05_aggregate_traffic_volume.py` | Detector-day and detector-hour totals from the monthly JARTIC archives, and traffic volume by station and day |
| 06 | `06_build_station_day.py` | `data/station_day.csv.gz`, `data/stations.csv` |
| 07 | `07_build_station_hour.py` | `data/station_hour.csv.gz` |

Steps 02, 04, 05 (the `stations` step), 06 and 07 were run again from the saved source files on 3 December 2026, and the two datasets were identical to the files in `data/`. Steps 01 and 03 download about 82,000 pages from the JMA website. In step 05, each monthly archive is several GB, and the months were processed one at a time (May–September for the daily totals, July–August for the hourly totals of the grid cells in `grid_cells_hourly.txt`).

Notes on the definitions:

- Crashes are kept when the date is valid and the coordinates are inside Japan. Of the 875,243 injury crashes recorded for May–September, 875,171 remained, and of the 196,643 recorded for October, 196,635 remained.
- Distances use a plane approximation (1 degree of latitude = 111 km; longitude scaled by the cosine of 35°).
- A detector-day is valid when 276 or more of the 288 5-min values are available. Detectors with valid days on at least 95% of the days of the month are used.
- In the JMA table of hourly values, the row for "h + 1 o'clock" holds the sunshine duration and precipitation of the 1 h before the time shown. These values are matched with the crashes in hour h.

## Where each result is

| Item in the manuscript | File in `results/` |
|---|---|
| RR by category of sunshine duration, by party type and time of day, by month, on cool and hot days (Fig. 1) | `daily_categories.csv` |
| Strata defined in four ways (Supplementary Table 1), traffic volume as the denominator, days without precipitation, measured values only | `daily_categories.csv` |
| RR per 1 h of sunshine, May–September (Fig. 2a) | `daily_per_hour.csv` |
| October validation (Fig. 2) | `october.csv` |
| RR per 1 h of sunshine by month, with indicators of snowfall and snow cover, December of 2019–2024 (Supplementary Fig. 1, Supplementary Table 3) | `monthly_per_hour.csv` |
| Temperature metrics before and after adjustment for sunshine duration, correlation with sunshine duration (Fig. 4, Supplementary Table 2) | `temperature_metrics.csv` |
| Daily maximum temperature of 33 °C versus 25 °C within categories of sunshine duration | `temperature_within_sunshine.csv` |
| Hourly models: point estimates, traffic volume ratio, check with dummy variables (Fig. 3) | `hourly.csv` |
| Bootstrap intervals of the hourly models (Fig. 3) and of the evening interaction | `hourly_bootstrap_intervals.csv` |
| RR at 06:00–15:59 and 16:00–18:59 and their ratio | `hourly_evening.csv` |

In `daily_categories.csv` and `october.csv`, each row is one category of sunshine duration of one model (`sunshine`), with the rate ratio (`rr`) and the 95% confidence interval (`lo`, `hi`). `stations` and `station_days` count the stations with one or more crashes in the sample of the model and their station-days.

In the analysis by month, the knots of the spline of daily maximum temperature are set from all station-days of the month with complete data. Stations without crashes in the month do not contribute to the likelihood.

## License and citation

The code is released under the MIT License (see `LICENSE`). The datasets in `data/` and the files in `results/` and `figures/` are released under the Creative Commons Attribution 4.0 International License (CC BY 4.0). When you use the traffic volume variables, please also name JARTIC as the original source, as in the sentences above.

Please cite the Zenodo records above. `CITATION.cff` holds the citation of the code.

### Maps

`results/prefecture_per_hour.csv` holds the rate ratio per 1 h of sunshine by prefecture of the weather station (all injury crashes, crashes involving bicycles, crashes involving motorcycles), with stations as clusters for the standard errors. The 14 forecast regions of Hokkaido are one group. In the interactive map, the color of the circles can be switched to the mean daily sunshine duration at the station in May–September 2019–2025, and the side panel shows the percentage of days in each category of daily sunshine duration (for a station) and the rate ratios by category of the main model (for the whole country, `results/daily_categories.csv`). The land background of the maps (`docs/land.geojson`) is made from the municipal boundaries of the 2020 Population Census (Statistics Bureau of Japan, e-Stat), generalized.

## Contact

Daisuke Matsushita, Osaka Metropolitan University (ORCID [0000-0002-6765-9366](https://orcid.org/0000-0002-6765-9366)). For questions and reports of errors, please open an issue: https://github.com/m138/japan-sunshine-crashes/issues
