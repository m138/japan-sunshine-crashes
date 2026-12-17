"""Daily maximum temperature and all injury crashes under different lag structures of temperature and sunshine duration (Supplementary Table 2b).

The comparison of temperature metrics (12_temperature_analysis.py) enters temperature on the same day and the previous day and sunshine duration on
the same day only. Here the rate ratio for daily maximum temperature (95th percentile versus median, as in 12_temperature_analysis.py) is estimated with
  A  temperature: same day and previous day; sunshine: none
  B  temperature: same day and previous day; sunshine: same day (linear term and indicator of 0 h)            [specification of Fig. 4]
  C  temperature: same day and previous day; sunshine: same day and previous day (linear term and indicator of 0 h for each day)
  D  temperature: same day only; sunshine: none
  E  temperature: same day only; sunshine: same day
  F  temperature: same day and previous day; sunshine: same day in the seven categories of Fig. 1
All models use the same station-days: those of 12_temperature_analysis.py for which sunshine duration on the previous day is also available.
Output: results/temperature_lag_structure.csv
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS, KNOT_PCT, main_sample, load_station_day, base_covariates, rcs, cpois, sun_categories

A, _ = main_sample()
M = A[A.month >= 5].dropna(subset=['tmean', 'tmin', 'tmean_prev', 'tmin_prev']).reset_index(drop=True)          # station-days of 12_temperature_analysis.py
knots = np.percentile(M.tmax, KNOT_PCT); p50, p95 = np.percentile(M.tmax, [50, 95])
P = load_station_day('apr_sep')[['station_id', 'date', 'sunshine']]                                             # sunshine duration on the previous calendar day
prev = P.assign(date=P.date + pd.Timedelta(days=1)).rename(columns={'sunshine': 'sunshine_prev'})
S = M.merge(prev, on=['station_id', 'date'], how='left'); n_all = len(S); S = S.dropna(subset=['sunshine_prev']).reset_index(drop=True)
print('station-days', n_all, '-> with sunshine duration on the previous day', len(S), 'injury crashes', int(S['all'].sum()), 'median and 95th percentile', p50, p95)
sun_lin = lambda v: np.column_stack([S[v].values, (S[v] == 0).astype(float)])
SPEC = [('A', True, 'None', []), ('B', True, 'Same day (linear term and indicator of 0 h)', [sun_lin('sunshine')]),
        ('C', True, 'Same day and previous day (linear term and indicator of 0 h for each day)', [sun_lin('sunshine'), sun_lin('sunshine_prev')]),
        ('D', False, 'None', []), ('E', False, 'Same day (linear term and indicator of 0 h)', [sun_lin('sunshine')]),
        ('F', True, 'Same day (seven categories)', [sun_categories(S.sunshine)])]
L = rcs(np.array([float(p95)]), knots)[0] - rcs(np.array([float(p50)]), knots)[0]; nb = len(L); rows = []
for name, prev_day, sun_label, sun_terms in SPEC:
    T = [rcs(S.tmax.values, knots)] + ([rcs(S.tmax_prev.values, knots)] if prev_day else []); nt = nb * len(T)
    X = np.hstack(T + [base_covariates(S)] + sun_terms); keep = X.std(0) > 0; keep[:nt] = True; X = X[:, keep]
    b, se, V, n = cpois(S['all'].values, X, S.stratum.values, S.forecast_region.values)
    v = np.zeros(len(b)); v[:nt] = np.tile(L, len(T)); e = v @ b; s = np.sqrt(v @ V @ v)
    rows.append(dict(model=name, temperature='Same day and previous day' if prev_day else 'Same day only', sunshine=sun_label, median=p50, p95=p95,
                     rr=np.exp(e), lo=np.exp(e - 1.96 * s), hi=np.exp(e + 1.96 * s), events=int(S['all'].sum()), station_days=len(S)))
    print(name, rows[-1]['temperature'], '|', sun_label, '|', round(rows[-1]['rr'], 4), round(rows[-1]['lo'], 4), round(rows[-1]['hi'], 4), flush=True)
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'temperature_lag_structure.csv'), index=False)
