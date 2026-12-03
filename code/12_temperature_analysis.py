"""Comparison of temperature metrics with and without adjustment for sunshine duration (Results, fourth section; Fig. 4; Supplementary Table 2).

Daily maximum, mean and minimum temperature are entered in separate models (restricted cubic splines on the same day and the previous day).
The contrast is the 95th percentile versus the median of each metric on both days.
Output: results/temperature_metrics.csv, results/temperature_within_sunshine.csv.
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS, KNOT_PCT, main_sample, base_covariates, rcs, cpois

A, _ = main_sample()
M = A[A.month >= 5].dropna(subset=['tmean', 'tmin', 'tmean_prev', 'tmin_prev']).reset_index(drop=True)
print('station-days', len(M), 'injury crashes', int(M['all'].sum()))
within = lambda v: M[v] - M.groupby('stratum')[v].transform('mean')
corr = {m: float(np.corrcoef(within(m), within('sunshine'))[0, 1]) for m in ['tmax', 'tmean', 'tmin']}
print('correlation with sunshine duration within station and week:', {k: round(v, 3) for k, v in corr.items()})


def temperature_model(Q, metric, outcome, knots, target, reference, sunshine):
    """Rate ratio for the metric at `target` on both days versus `reference` on both days."""
    B0, B1 = rcs(Q[metric].values, knots), rcs(Q[metric + '_prev'].values, knots); nb = B0.shape[1]
    C = [base_covariates(Q)] + ([np.column_stack([Q.sunshine.values, (Q.sunshine == 0).astype(float)])] if sunshine else [])
    X = np.hstack([B0, B1] + C); keep = X.std(0) > 0; keep[:2 * nb] = True; X = X[:, keep]
    b, se, V, n = cpois(Q[outcome].values, X, Q.stratum.values, Q.forecast_region.values)
    L = rcs(np.array([float(target)]), knots)[0] - rcs(np.array([float(reference)]), knots)[0]
    v = np.zeros(len(b)); v[:nb] = L; v[nb:2 * nb] = L; e = v @ b; s = np.sqrt(v @ V @ v)
    return float(np.exp(e)), float(np.exp(e - 1.96 * s)), float(np.exp(e + 1.96 * s))


rows = []
for metric, name in [('tmax', 'Daily maximum temperature'), ('tmean', 'Daily mean temperature'), ('tmin', 'Daily minimum temperature')]:
    knots = np.percentile(M[metric], KNOT_PCT); p50, p95 = np.percentile(M[metric], [50, 95])
    for sunshine in (False, True):
        for o in ['all', 'fatal']:
            r = temperature_model(M, metric, o, knots, p95, p50, sunshine)
            rows.append(dict(metric=name, outcome=o, adjusted_for_sunshine=sunshine, median=p50, p95=p95, rr=r[0], lo=r[1], hi=r[2], events=int(M[o].sum()),
                             station_days=len(M), correlation_with_sunshine=corr[metric]))
            print(name, o, sunshine, round(p50, 1), round(p95, 1), [round(x, 3) for x in r], flush=True)
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'temperature_metrics.csv'), index=False)

# daily maximum temperature of 33 versus 25 deg C (both days) within categories of sunshine duration.
# The categories are wide, so sunshine duration is also adjusted for within each category (linear term and indicator of 0 h).
A2, K = main_sample(); M2 = A2[A2.month >= 5]
rows = []
for lo, hi in [(0, 3), (3, 8), (8, 15)]:
    Q = M2[(M2.sunshine >= lo) & (M2.sunshine < hi)]
    Q = Q[Q.groupby('stratum').tmax.transform('size') >= 2]            # strata with two or more days in the category
    Q = Q[Q.groupby('stratum')['all'].transform('sum') > 0].reset_index(drop=True)     # and one or more crashes
    for adj in (True, False):
        r = temperature_model(Q, 'tmax', 'all', K, 33, 25, sunshine=adj)
        rows.append(dict(sunshine=f'{lo} to <{hi} h', adjusted_for_sunshine_within_category=adj, station_days=len(Q), stations=Q.station_id.nunique(),
                         events=int(Q['all'].sum()), days_33_or_higher=int((Q.tmax >= 33).sum()), rr=r[0], lo=r[1], hi=r[2])); print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'temperature_within_sunshine.csv'), index=False)
