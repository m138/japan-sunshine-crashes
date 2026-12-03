#!/bin/sh
# Reproduce the results and figures from the datasets in data/ (about 4 min on four cores).
# The bootstrap replicates in results/bootstrap/ are read as they are; see README.md for how to compute them again.
set -e
cd "$(dirname "$0")/code"
python3 10_daily_analysis.py
python3 11_monthly_analysis.py
python3 12_temperature_analysis.py
python3 20_hourly_analysis.py
python3 21_hourly_bootstrap.py summarize
python3 30_figures.py
