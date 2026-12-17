"""Checks of the traffic volume in the hourly analysis (Results, third section; Fig. 3a).

1. Traffic volume itself with the fixed effects of the main hourly model (station x day of the week x hour): ratio of the traffic volume per
   detector in hours with full sunshine to hours with less than 30 min of sunshine. 20_hourly_analysis.py estimates the same ratio with
   fixed effects for hour that are common to all stations.
2. Main hourly model with the log of the traffic volume per detector entered as a covariate with a free coefficient instead of an offset
   (an offset fixes the coefficient at 1, that is, crashes proportional to traffic volume).
3. The model of 2 with public holidays and the Obon holiday period (13-16 August) treated as a separate day type in the fixed effects
   (station x day type x hour; point estimates only). The coefficient of log traffic volume is identified from the deviations of the hourly
   traffic volume from the usual pattern of the station, day type and hour, and holidays are one source of such deviations.

  python3 22_hourly_traffic_checks.py                              point estimates -> results/hourly_traffic_checks.csv
  python3 22_hourly_traffic_checks.py run <model> <seed> <reps>    cluster bootstrap -> results/bootstrap/<model>_seed<seed>.csv
  python3 22_hourly_traffic_checks.py summarize                    adds the percentile intervals to results/hourly_traffic_checks.csv
Models: volume_ratio, free_coefficient.
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS, DATA, cpois
from hourly_common import load_station_hour, design, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); OUT = os.path.join(RESULTS, 'hourly_traffic_checks.csv')


def fit(Q, outcome, log_volume_covariate=False, cell=station_dow_hour, max_iter=400):
    """Conditional Poisson model with station x day of the week x hour fixed effects (same algorithm as hourly_common.fit_cell_effects).
    log_volume_covariate=True appends the log of the traffic volume per detector as the last covariate. No offset is used.
    Returns (coefficients, standard errors, rows used, cells, iterations)."""
    Q = Q.assign(cell=cell(Q)); Q = Q[Q.groupby('cell')[outcome].transform('sum') > 0].reset_index(drop=True)
    y = Q[outcome].values.astype(float); X = design(Q, False)
    if log_volume_covariate: X = np.hstack([X, np.log(Q.volume_per_detector.values)[:, None]])
    cid = pd.factorize(Q.cell)[0]; c = np.zeros(cid.max() + 1); s = pd.factorize(Q.stratum)[0]; ny = np.bincount(s, weights=y); b = None
    for it in range(max_iter):
        bb, se, V, n = cpois(y, X, Q.stratum.values, Q.forecast_region.values, c[cid])
        eta = X @ bb + c[cid]; w = np.exp(eta - eta.max()); mu = ny[s] * w / np.bincount(s, weights=w)[s]
        c += np.log(np.bincount(cid, weights=y) / np.maximum(np.bincount(cid, weights=mu), 1e-300)); c -= c.mean()
        if b is not None and np.abs(bb - b).max() < 1e-6: break
        b = bb
    return bb, se, len(Q), int(cid.max() + 1), it


MODELS = {'volume_ratio': dict(outcome='volume_per_detector'), 'free_coefficient': dict(outcome='all', log_volume_covariate=True)}
arg = sys.argv[1] if len(sys.argv) > 1 else 'point'
if arg == 'point':
    Q = load_station_hour(); rows = []
    b, se, n, cells, it = fit(Q, **MODELS['volume_ratio']); print('volume_ratio', n, cells, it, np.exp(b[1]), flush=True)
    rows.append(dict(model='volume_ratio', quantity='Traffic volume ratio, full sunshine versus <30 min', station_hours=n, fixed_effects=cells, iterations=it,
                     estimate=np.exp(b[1]), lo_robust=np.exp(b[1] - 1.96 * se[1]), hi_robust=np.exp(b[1] + 1.96 * se[1])))
    b, se, n, cells, it = fit(Q, **MODELS['free_coefficient']); print('free_coefficient', n, cells, it, np.exp(b[1]), b[-1], flush=True)
    rows.append(dict(model='free_coefficient', quantity='RR of full sunshine, all injury crashes', station_hours=n, fixed_effects=cells, iterations=it,
                     estimate=np.exp(b[1]), lo_robust=np.exp(b[1] - 1.96 * se[1]), hi_robust=np.exp(b[1] + 1.96 * se[1])))
    rows.append(dict(model='free_coefficient', quantity='Coefficient of log traffic volume per detector', station_hours=n, fixed_effects=cells, iterations=it,
                     estimate=b[-1], lo_robust=b[-1] - 1.96 * se[-1], hi_robust=b[-1] + 1.96 * se[-1]))
    H = pd.read_csv(os.path.join(DATA, 'station_day.csv.gz'), usecols=['date', 'public_holiday'], parse_dates=['date']).drop_duplicates('date')
    md = Q.date.dt.month * 100 + Q.date.dt.day; Q['special'] = Q.date.isin(set(H[H.public_holiday == 1].date)) | md.between(813, 816)
    day_type = lambda Q: Q.station_id + '_' + np.where(Q.special, 7, Q.dow).astype(str) + '_' + Q.hour.astype(str)
    b, se, n, cells, it = fit(Q, 'all', True, cell=day_type); print('free_coefficient_day_type', n, cells, it, np.exp(b[1]), b[-1], int(Q.special.sum()), flush=True)
    rows.append(dict(model='free_coefficient_day_type', quantity='RR of full sunshine, holidays and Obon as a separate day type', station_hours=n, fixed_effects=cells, iterations=it, estimate=np.exp(b[1])))
    rows.append(dict(model='free_coefficient_day_type', quantity='Coefficient of log traffic volume, holidays and Obon as a separate day type', station_hours=n, fixed_effects=cells, iterations=it, estimate=b[-1]))
    pd.DataFrame(rows).to_csv(OUT, index=False); print(pd.DataFrame(rows).round(4).to_string())
elif arg == 'run':
    model, seed, R = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); Q = load_station_hour(); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        b = fit(resample(Q, rng), **MODELS[model])[0]
        out.append(dict(model=model, seed=seed, replicate=r + 1, log_rr=b[1], **({'coef_log_volume': b[-1]} if model == 'free_coefficient' else {})))
        print(r + 1, np.exp(b[1]).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'{model}_seed{seed}.csv'), index=False)
else:
    T = pd.read_csv(OUT)
    for model in MODELS:
        fs = sorted(glob.glob(os.path.join(BOOT, f'{model}_seed*.csv')))
        if not fs: continue
        D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
        for q, x in [('ratio' if model == 'volume_ratio' else 'RR of full sunshine', np.exp(D.log_rr))] + ([('Coefficient', D.coef_log_volume)] if model == 'free_coefficient' else []):
            m = (T.model == model) & T.quantity.str.contains(q, case=False)
            if 'replicates' not in T: T['replicates'] = np.nan; T['lo_bootstrap'] = np.nan; T['hi_bootstrap'] = np.nan
            T.loc[m, 'replicates'] = len(D); T.loc[m, 'lo_bootstrap'], T.loc[m, 'hi_bootstrap'] = np.percentile(x, [2.5, 97.5])
    T.to_csv(OUT, index=False); print(T.round(4).to_string())
