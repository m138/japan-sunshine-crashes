"""Daily analysis of May-September (Results, first section; Fig. 1; Supplementary Table 1).

Time-stratified case-crossover design fitted as a conditional Poisson regression (strata: station x year x ISO week; cluster-robust
standard errors by forecast region). Output: results/daily_categories.csv and results/daily_per_hour.csv.
"""
import os
import pandas as pd
from common import RESULTS, main_sample, fit_sunshine

A, K = main_sample()                      # April-September, complete rows; knots of daily maximum temperature
M = A[A.month >= 5].copy()                # main analysis: May-September
print('stations', M.station_id.nunique(), 'station-days', len(M), 'injury crashes', int(M['all'].sum()))
print('knots of daily maximum temperature (deg C):', K.round(1))
print('station-days with <1 h of sunshine:', int((M.sunshine < 1).sum()), '; of these with 35 deg C or higher:', int(((M.sunshine < 1) & (M.tmax >= 35)).sum()))
obs = M.station_type == 'observatory'
print('station-days by source of sunshine duration:', {'observatories': (int(obs.sum()), M[obs].station_id.nunique()),
      'AMeDAS 2019-2020': (int((~obs & (M.year <= 2020)).sum()), M[~obs & (M.year <= 2020)].station_id.nunique()),
      'AMeDAS 2021-2025': (int((~obs & (M.year >= 2021)).sum()), M[~obs & (M.year >= 2021)].station_id.nunique())})

cat, lin = [], []


def run(label, Q, outcome, **kw):
    r = fit_sunshine(Q, outcome, K, **kw)
    (lin if kw.get('form') == 'per_hour' else cat).extend(dict(analysis=label, **x) for x in r)
    print(label, outcome, ' '.join(f"{x['rr']:.3f}" for x in r), flush=True)


# main model, with and without adjustment for daily maximum temperature
run('Main model', M, 'all')
run('Without adjustment for temperature', M, 'all', temperature=False)
# by party type, severity and time of day (Fig. 1b)
for o in ['fatal', 'pedestrian', 'bicycle', 'motorcycle', 'four_wheel_collision', 'primary_65plus', 'h06_09', 'h10_15', 'h16_19', 'night']:
    run('Main model', M, o)
# control days chosen in different ways (Supplementary Table 1)
M['half_month'] = M.station_id + '_' + M.year.astype(str) + '_' + M.month.astype(str) + '_' + (M.date.dt.day > 15).astype(str)
M['month_stratum'] = M.station_id + '_' + M.year.astype(str) + '_' + M.month.astype(str)
M['month_dow'] = M.month_stratum + '_' + M.dow.astype(str)
run('Strata: station x year x half-month', M, 'all', strata='half_month')
run('Strata: station x year x month', M, 'all', strata='month_stratum')
run('Strata: station x year x month x day of week', M, 'all', strata='month_dow', day_of_week=False)
# observed traffic volume as the denominator (log of the mean daily volume per detector as the offset)
V = M[M.traffic_volume > 0].copy(); V['volume_per_detector'] = V.traffic_volume / V.n_detectors
run('Traffic volume as the denominator', V, 'all', offset='volume_per_detector')
# days without precipitation
run('Days without precipitation', M[M.precip == 0], 'all')
# values measured by sunshine recorders (AMeDAS stations: until 2020; observatories: all years)
run('Meteorological observatories and special automated weather stations', M[obs], 'all')
run('AMeDAS stations, 2019-2020 (measured)', M[~obs & (M.year <= 2020)], 'all')
run('AMeDAS stations, 2021-2025 (satellite-based estimates)', M[~obs & (M.year >= 2021)], 'all')
run('Measured values only', M[obs | (M.year <= 2020)], 'all')
# by month (April as a supplement) and on cool and hot days (Fig. 1c)
for m, name in zip(range(4, 10), ['April', 'May', 'June', 'July', 'August', 'September']):
    run(name, A[A.month == m], 'all')
run('April-May, daily maximum temperature below 25 deg C', A[(A.month <= 5) & (A.tmax < 25)], 'all')
run('July-August, daily maximum temperature 30 deg C or higher', A[A.month.between(7, 8) & (A.tmax >= 30)], 'all')
# rate ratio per 1 h of sunshine (linear term with a separate indicator for 0 h; Fig. 2)
for o in ['all', 'four_wheel_collision', 'bicycle', 'motorcycle', 'night', 'fatal']:
    run('May-September, per 1 h of sunshine', M, o, form='per_hour')

pd.DataFrame(cat).to_csv(os.path.join(RESULTS, 'daily_categories.csv'), index=False)
pd.DataFrame(lin).to_csv(os.path.join(RESULTS, 'daily_per_hour.csv'), index=False)
