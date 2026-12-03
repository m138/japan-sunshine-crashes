# Station-day and station-hour datasets of sunshine duration and road traffic injury crashes in Japan, 2019–2025

Datasets for the manuscript "Longer sunshine duration is associated with more road traffic injury crashes in Japan" (Daisuke Matsushita, Osaka Metropolitan University).

| File | Content |
|---|---|
| `station_day.csv.gz` | Station-day dataset (1,957,363 rows): daily weather, numbers of injury crashes and daily traffic volume |
| `station_hour.csv.gz` | Station-hour dataset (225,045 rows): 40 meteorological observatories, July–August, hours 06–18 |
| `stations.csv` | The 769 weather stations in the datasets |

The code that builds and analyzes these files is at https://github.com/m138/japan-sunshine-crashes and is archived on Zenodo (https://doi.org/10.5281/zenodo.24773529). This dataset: https://doi.org/10.5281/zenodo.24773500.

License: Creative Commons Attribution 4.0 International (CC BY 4.0).

## Variables

### station_day.csv.gz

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

### station_hour.csv.gz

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

### stations.csv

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

## Contact

Daisuke Matsushita, Osaka Metropolitan University (ORCID [0000-0002-6765-9366](https://orcid.org/0000-0002-6765-9366)). For questions and reports of errors, please open an issue: https://github.com/m138/japan-sunshine-crashes/issues
