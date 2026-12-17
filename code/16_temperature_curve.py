"""Rate ratio of all injury crashes along daily maximum temperature, with and without adjustment for sunshine duration (Supplementary Table 2c).

The model is that of 12_temperature_analysis.py for daily maximum temperature (restricted cubic splines on the same day and the previous day,
station-days of May-September with the three temperature metrics and sunshine duration). The rate ratio compares each temperature on both days
with the median on both days, at every 1 deg C from the 1st to the 99th percentile of daily maximum temperature.
Output: results/temperature_curve.csv
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS, KNOT_PCT, main_sample, base_covariates, rcs, cpois

A, _ = main_sample()
M = A[A.month >= 5].dropna(subset=['tmean', 'tmin', 'tmean_prev', 'tmin_prev']).reset_index(drop=True)          # station-days of 12_temperature_analysis.py
knots = np.percentile(M.tmax, KNOT_PCT); p1, p50, p99 = np.percentile(M.tmax, [1, 50, 99])
grid = np.arange(np.ceil(p1), np.floor(p99) + 1); pct = [float((M.tmax < t).mean() * 100) for t in grid]
print('station-days', len(M), 'injury crashes', int(M['all'].sum()), 'median', p50, '1st and 99th percentile', p1, p99)
B0, B1 = rcs(M.tmax.values, knots), rcs(M.tmax_prev.values, knots); nb = B0.shape[1]; rows = []
for sunshine in (False, True):
    C = [base_covariates(M)] + ([np.column_stack([M.sunshine.values, (M.sunshine == 0).astype(float)])] if sunshine else [])
    X = np.hstack([B0, B1] + C); keep = X.std(0) > 0; keep[:2 * nb] = True; X = X[:, keep]
    b, se, V, n = cpois(M['all'].values, X, M.stratum.values, M.forecast_region.values)
    for t, q in zip(grid, pct):
        L = rcs(np.array([float(t)]), knots)[0] - rcs(np.array([float(p50)]), knots)[0]
        v = np.zeros(len(b)); v[:nb] = L; v[nb:2 * nb] = L; e = v @ b; s = np.sqrt(v @ V @ v)
        rows.append(dict(adjusted_for_sunshine=sunshine, temperature=t, reference=p50, percent_of_station_days_below=q, rr=np.exp(e), lo=np.exp(e - 1.96 * s), hi=np.exp(e + 1.96 * s),
                         events=int(M['all'].sum()), station_days=len(M)))
T = pd.DataFrame(rows); T.to_csv(os.path.join(RESULTS, 'temperature_curve.csv'), index=False)
print(T.pivot(index='temperature', columns='adjusted_for_sunshine', values=['rr', 'lo', 'hi']).round(3).to_string())
