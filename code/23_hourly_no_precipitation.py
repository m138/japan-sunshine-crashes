"""Hourly analysis restricted to hours and days without precipitation (sensitivity analysis of the hourly analysis; Supplementary Table 5).

The main hourly model (station x day strata, station x day of the week x hour fixed effects, traffic volume offset) is fitted to
  A  hours with 0 mm of precipitation in the hour,
  B  hours from 08:00 with 0 mm of precipitation in the hour and in the two preceding hours,
  C  days with 0 mm of daily precipitation at the station (station-day dataset),
for all injury crashes and for collisions between four-wheeled vehicles. The precipitation indicators are constant in A-C and are dropped.
The rate ratio compares hours with full sunshine with hours with less than 30 min of sunshine.

  python3 23_hourly_no_precipitation.py                               point estimates -> results/hourly_no_precipitation.csv
  python3 23_hourly_no_precipitation.py run <sample> <outcome> <seed> <reps>   cluster bootstrap -> results/bootstrap/noprecip_<sample>_<outcome>_seed<seed>.csv
  python3 23_hourly_no_precipitation.py summarize                     adds the percentile intervals to results/hourly_no_precipitation.csv
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS, DATA, cpois
from hourly_common import load_station_hour, design, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); OUT = os.path.join(RESULTS, 'hourly_no_precipitation.csv')
LABEL = {'main': 'All eligible station-hours (main model)', 'A': 'A: 0 mm of precipitation in the hour', 'B': 'B: 0 mm in the hour and in the two preceding hours (08:00-18:59)',
         'C': 'C: days with 0 mm of daily precipitation'}


def samples():
    """Station-hours of the hourly analysis with the indicators of the three restricted samples."""
    Q = load_station_hour()
    W = pd.read_csv(os.path.join(DATA, 'station_hour.csv.gz'), dtype={'station_id': str}, parse_dates=['date'], usecols=['station_id', 'date', 'hour', 'precip'])
    for k in (1, 2):                                                       # precipitation k hours earlier (all station-hours with weather data, also those without traffic volume)
        L = W.assign(hour=W.hour + k).rename(columns={'precip': f'precip_lag{k}'}); Q = Q.merge(L, on=['station_id', 'date', 'hour'], how='left')
    D = pd.read_csv(os.path.join(DATA, 'station_day.csv.gz'), dtype={'station_id': str}, parse_dates=['date'], usecols=['station_id', 'date', 'precip']).rename(columns={'precip': 'precip_day'})
    Q = Q.merge(D.drop_duplicates(['station_id', 'date']), on=['station_id', 'date'], how='left')
    Q['A'] = Q.precip == 0; Q['B'] = (Q.hour >= 8) & (Q.precip == 0) & (Q.precip_lag1 == 0) & (Q.precip_lag2 == 0); Q['C'] = Q.precip_day == 0; Q['main'] = True
    return Q


def fit(Q, outcome, max_iter=400):
    """Main hourly model (as hourly_common.fit_cell_effects) with constant covariates dropped. Returns (coef, se, rows, cells, iterations)."""
    Q = Q.assign(cell=station_dow_hour(Q)); Q = Q[Q.groupby('cell')[outcome].transform('sum') > 0].reset_index(drop=True)
    y = Q[outcome].values.astype(float); X = design(Q, False); keep = X.std(0) > 0; keep[:2] = True; X = X[:, keep]
    base = np.log(Q.volume_per_detector.values); cid = pd.factorize(Q.cell)[0]; c = np.zeros(cid.max() + 1); s = pd.factorize(Q.stratum)[0]; ny = np.bincount(s, weights=y); b = None
    for it in range(max_iter):
        bb, se, V, n = cpois(y, X, Q.stratum.values, Q.forecast_region.values, base + c[cid])
        eta = X @ bb + base + c[cid]; w = np.exp(eta - eta.max()); mu = ny[s] * w / np.bincount(s, weights=w)[s]
        c += np.log(np.bincount(cid, weights=y) / np.maximum(np.bincount(cid, weights=mu), 1e-300)); c -= c.mean()
        if b is not None and np.abs(bb - b).max() < 1e-6: break
        b = bb
    return bb, se, len(Q), int(cid.max() + 1), it


arg = sys.argv[1] if len(sys.argv) > 1 else 'point'
if arg == 'point':
    Q = samples(); rows = []
    for k in ['main', 'A', 'B', 'C']:
        S = Q[Q[k]].reset_index(drop=True); full = (S.sunshine >= 1).sum(); low = (S.sunshine < 0.5).sum()
        for o in ['all', 'four_wheel_collision']:
            b, se, n, cells, it = fit(S, o)
            rows.append(dict(sample=k, label=LABEL[k], outcome=o, eligible_station_hours=len(S), station_days=S.stratum.nunique(), hours_full_sunshine=int(full), hours_under_30min=int(low),
                             events=int(S[o].sum()), station_hours_used=n, fixed_effects=cells, iterations=it, rr=np.exp(b[1]), lo_robust=np.exp(b[1] - 1.96 * se[1]), hi_robust=np.exp(b[1] + 1.96 * se[1])))
            print({x: (round(v, 4) if isinstance(v, float) else v) for x, v in rows[-1].items() if x != 'label'}, flush=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
elif arg == 'run':
    k, o, seed, R = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); Q = samples(); Q = Q[Q[k]].reset_index(drop=True); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        b = fit(resample(Q, rng), o)[0]; out.append(dict(sample=k, outcome=o, seed=seed, replicate=r + 1, log_rr=b[1])); print(r + 1, np.exp(b[1]).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'noprecip_{k}_{o}_seed{seed}.csv'), index=False)
else:
    T = pd.read_csv(OUT)
    for c_ in ('replicates', 'lo_bootstrap', 'hi_bootstrap'): T[c_] = np.nan
    for i, r in T.iterrows():
        fs = sorted(glob.glob(os.path.join(BOOT, f'noprecip_{r["sample"]}_{r.outcome}_seed*.csv')))
        if not fs: continue
        D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
        T.loc[i, 'replicates'] = len(D); T.loc[i, 'lo_bootstrap'], T.loc[i, 'hi_bootstrap'] = np.exp(np.percentile(D.log_rr, [2.5, 97.5]))
    T.to_csv(OUT, index=False); print(T.drop(columns='label').round(4).to_string())
