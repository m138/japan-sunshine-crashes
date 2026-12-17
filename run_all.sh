#!/bin/sh
# Reproduce the results and figures from the datasets in data/ (about 7 min on four cores).
# The bootstrap replicates in results/bootstrap/ are read as they are; see README.md for how to compute them again.
set -e
cd "$(dirname "$0")/code"
python3 10_daily_analysis.py
python3 11_monthly_analysis.py
python3 12_temperature_analysis.py
python3 13_table1.py
python3 14_temperature_lag_structure.py
python3 15_daily_additional_checks.py
python3 16_temperature_curve.py
python3 20_hourly_analysis.py
python3 21_hourly_bootstrap.py summarize
for s in 22_hourly_traffic_checks.py 23_hourly_no_precipitation.py 24_hourly_sunshine_categories.py 25_hourly_temperature_sunshine.py 26_hourly_temperature_spline.py; do
  python3 $s             # point estimates
  python3 $s summarize   # percentile intervals from the replicates in results/bootstrap/
done
python3 30_figures.py
