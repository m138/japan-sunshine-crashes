"""Hourly analysis: sensitivity analysis with hourly temperature as a restricted cubic spline (Supplementary Table 7).

The main hourly model (20_hourly_analysis.py: station x day strata, station x day of the week x hour fixed effects, traffic volume offset,
precipitation in the hour) contains hourly temperature as a linear term and a term for the part above 30 deg C. Here the two terms are replaced by
a restricted cubic spline with knots at the 5th, 27.5th, 50th, 72.5th and 95th percentiles of hourly temperature in the sample (the percentiles
used for daily maximum temperature in the daily analysis). Two models are fitted to the same station-hours for all injury crashes:
  temperature_only   without the indicators of sunshine duration
  both               with the indicators of sunshine duration
The rate ratio for temperature is reported for the two contrasts between percentiles of 25_hourly_temperature_sunshine.py and for 22.5, 25, 27.5,
32.5 and 35 deg C relative to 30 deg C. The fitted curves (rate ratio relative to 30 deg C at every 0.5 deg C from the 1st to the 99th percentile of
hourly temperature) are written to results/hourly_temperature_spline_curve.csv.
The two models are fitted to
  main  all eligible station-hours,
  B     hours from 08:00 with 0 mm of precipitation in the hour and in the two preceding hours (sample B of 23_hourly_no_precipitation.py;
        the precipitation indicators are constant and are dropped), to see whether the association with low temperatures depends on recent precipitation,
  H08   all eligible station-hours from 08:00 (the hours of sample B without the restriction on precipitation), to separate the exclusion of
        the hours before 08:00 from the exclusion of the hours with recent precipitation.

  python3 26_hourly_temperature_spline.py                              point estimates -> results/hourly_temperature_spline.csv, results/hourly_temperature_spline_curve.csv
  python3 26_hourly_temperature_spline.py run <sample> <seed> <reps>   cluster bootstrap (both models are fitted to each bootstrap sample; the knots stay fixed)
                                                                       -> results/bootstrap/spline_<sample>_seed<seed>.csv
  python3 26_hourly_temperature_spline.py summarize                    adds the percentile intervals to the two result files
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS, DATA, KNOT_PCT, cpois, rcs
from hourly_common import load_station_hour, design, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); OUT = os.path.join(RESULTS, 'hourly_temperature_spline.csv'); OUT_CURVE = os.path.join(RESULTS, 'hourly_temperature_spline_curve.csv')
MODELS = {'temperature_only': False, 'both': True}        # model -> with the indicators of sunshine duration
LABEL = {'main': 'All eligible station-hours', 'B': 'B: 0 mm in the hour and in the two preceding hours (08:00-18:59)', 'H08': 'All eligible station-hours from 08:00 (08:00-18:59)'}
OUTCOME = 'all'; REFERENCE = 30.0
NS = len(KNOT_PCT) - 1; SP = [f's{j}' for j in range(NS)]  # spline terms: linear term and len(knots) - 2 nonlinear terms


def samples():
    """Station-hours of the hourly analysis with the indicators of the three samples."""
    Q = load_station_hour()
    W = pd.read_csv(os.path.join(DATA, 'station_hour.csv.gz'), dtype={'station_id': str}, parse_dates=['date'], usecols=['station_id', 'date', 'hour', 'precip'])
    for k in (1, 2):                                                       # precipitation k hours earlier (all station-hours with weather data, also those without traffic volume)
        L = W.assign(hour=W.hour + k).rename(columns={'precip': f'precip_lag{k}'}); Q = Q.merge(L, on=['station_id', 'date', 'hour'], how='left')
    Q['main'] = True; Q['B'] = (Q.hour >= 8) & (Q.precip == 0) & (Q.precip_lag1 == 0) & (Q.precip_lag2 == 0); Q['H08'] = Q.hour >= 8
    return Q


def fit(Q, sunshine, knots, max_iter=400):
    """Main hourly model (as hourly_common.fit_cell_effects) with a restricted cubic spline of hourly temperature, with or without the indicators
    of sunshine duration; constant covariates are dropped. Returns (coefficients by name, covariance by name, rows used, cells, iterations)."""
    Q = Q.assign(cell=station_dow_hour(Q)); Q = Q[Q.groupby('cell')[OUTCOME].transform('sum') > 0].reset_index(drop=True)
    y = Q[OUTCOME].values.astype(float); D = design(Q, False)                                    # [0] 0.5 to <1.0 h, [1] full hour, [2-4] precipitation, [5-6] temperature
    cols = (['part', 'full'] if sunshine else []) + ['precip_any', 'precip_1mm', 'precip_10mm'] + SP
    X = np.hstack([D[:, (0 if sunshine else 2):5], rcs(Q.temperature.values, knots)]); keep = X.std(0) > 0; X = X[:, keep]; cols = [c_ for c_, k in zip(cols, keep) if k]
    base = np.log(Q.volume_per_detector.values); cid = pd.factorize(Q.cell)[0]; c = np.zeros(cid.max() + 1); s = pd.factorize(Q.stratum)[0]; ny = np.bincount(s, weights=y); b = None
    for it in range(max_iter):
        bb, se, V, n = cpois(y, X, Q.stratum.values, Q.forecast_region.values, base + c[cid])
        eta = X @ bb + base + c[cid]; w = np.exp(eta - eta.max()); mu = ny[s] * w / np.bincount(s, weights=w)[s]
        c += np.log(np.bincount(cid, weights=y) / np.maximum(np.bincount(cid, weights=mu), 1e-300)); c -= c.mean()
        if b is not None and np.abs(bb - b).max() < 1e-6: break
        b = bb
    return pd.Series(bb, cols), pd.DataFrame(V, cols, cols), len(Q), int(cid.max() + 1), it


def contrasts(Q):
    """Temperature contrasts (reference, temperature): two between percentiles of hourly temperature, rounded to 0.1 deg C as reported, and five relative to 30 deg C."""
    p = np.round(np.percentile(Q.temperature, [25, 50, 75, 95]), 1)
    return {'95th percentile versus median': (p[1], p[3]), '75th versus 25th percentile': (p[0], p[2]), **{f'{t:g} versus {REFERENCE:g} deg C': (REFERENCE, t) for t in (22.5, 25.0, 27.5, 32.5, 35.0)}}


def weights(reference, temperature, knots):
    """Weights of the spline terms for the log rate ratio of `temperature` versus `reference`."""
    return rcs(np.array([float(temperature)]), knots)[0] - rcs(np.array([float(reference)]), knots)[0]


def grid(Q):
    """Temperatures of the fitted curve: every 0.5 deg C from the 1st to the 99th percentile of hourly temperature."""
    lo, hi = np.percentile(Q.temperature, [1, 99]); return np.arange(np.ceil(lo * 2) / 2, np.floor(hi * 2) / 2 + 0.25, 0.5)


QUANT = [('RR for 0.5 to <1.0 h of sunshine', 'part'), ('RR for the full hour of sunshine', 'full')]
arg = sys.argv[1] if len(sys.argv) > 1 else 'point'
Q = samples(); K = np.percentile(Q.temperature, KNOT_PCT)             # knots from all eligible station-hours, also for sample B
if arg == 'point':
    print('knots of hourly temperature (deg C):', K.round(2)); C = contrasts(Q); rows = []; curve = []
    for smp in LABEL:
        S = Q[Q[smp]].reset_index(drop=True)
        for model, sunshine in MODELS.items():
            b, V, n, cells, it = fit(S, sunshine, K); print(smp, model, n, cells, it, b.round(4).to_dict(), flush=True)
            info = dict(sample=smp, label=LABEL[smp], model=model, eligible_station_hours=len(S), station_hours=n, fixed_effects=cells, iterations=it, knots=' '.join(f'{k:g}' for k in K))
            for label, name in QUANT:
                if name in b: rows.append(dict(info, quantity=label, estimate=np.exp(b[name]), lo_robust=np.exp(b[name] - 1.96 * np.sqrt(V.loc[name, name])), hi_robust=np.exp(b[name] + 1.96 * np.sqrt(V.loc[name, name]))))
            for k, (ref, t) in C.items():
                v = weights(ref, t, K); e = v @ b[SP].values; sd = np.sqrt(v @ V.loc[SP, SP].values @ v)
                rows.append(dict(info, quantity=f'RR for hourly temperature, {k}', reference=ref, temperature=t, estimate=np.exp(e), lo_robust=np.exp(e - 1.96 * sd), hi_robust=np.exp(e + 1.96 * sd)))
            curve += [dict(sample=smp, model=model, temperature=t, reference=REFERENCE, estimate=np.exp(weights(REFERENCE, t, K) @ b[SP].values)) for t in grid(Q)]
    T = pd.DataFrame(rows)[['sample', 'label', 'model', 'quantity', 'reference', 'temperature', 'eligible_station_hours', 'station_hours', 'fixed_effects', 'iterations', 'knots', 'estimate', 'lo_robust', 'hi_robust']]
    T.to_csv(OUT, index=False); print(T.drop(columns=['label', 'knots']).round(4).to_string()); pd.DataFrame(curve).to_csv(OUT_CURVE, index=False)
elif arg == 'run':
    smp, seed, R = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); S = Q[Q[smp]].reset_index(drop=True); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        B = resample(S, rng); row = dict(sample=smp, seed=seed, replicate=r + 1)
        for model, sunshine in MODELS.items():
            b = fit(B, sunshine, K)[0]; row.update({f'{model}__{name}': b[name] for name in ['part', 'full'] + SP if name in b})
        out.append(row); print(r + 1, np.exp(row['both__full']).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'spline_{smp}_seed{seed}.csv'), index=False)
else:
    T = pd.read_csv(OUT); G = pd.read_csv(OUT_CURVE)
    D = {smp: pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(BOOT, f'spline_{smp}_seed*.csv')))], ignore_index=True) for smp in LABEL}
    for c_ in ('replicates', 'lo_bootstrap', 'hi_bootstrap'): T[c_] = np.nan; G[c_] = np.nan
    for i, r in T.iterrows():
        name = dict(QUANT).get(r.quantity); B = D[r['sample']]
        x = B[f'{r.model}__{name}'] if name else B[[f'{r.model}__{s}' for s in SP]].values @ weights(r.reference, r.temperature, K)
        T.loc[i, 'replicates'] = len(B); T.loc[i, 'lo_bootstrap'], T.loc[i, 'hi_bootstrap'] = np.exp(np.percentile(x, [2.5, 97.5]))
    for i, r in G.iterrows():
        B = D[r['sample']]; x = B[[f'{r.model}__{s}' for s in SP]].values @ weights(r.reference, r.temperature, K)
        G.loc[i, 'replicates'] = len(B); G.loc[i, 'lo_bootstrap'], G.loc[i, 'hi_bootstrap'] = np.exp(np.percentile(x, [2.5, 97.5]))
    T.to_csv(OUT, index=False); G.to_csv(OUT_CURVE, index=False); print(T.drop(columns=['label', 'knots']).round(4).to_string()); print(G.round(4).to_string())
