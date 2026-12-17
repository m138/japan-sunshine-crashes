"""Hourly analysis: mutual adjustment of temperature and sunshine duration in the hour (Supplementary Table 6).

The main hourly model (20_hourly_analysis.py: station x day strata, station x day of the week x hour fixed effects, traffic volume offset,
precipitation in the hour) contains hourly temperature (a linear term and a term for the part above 30 deg C) and two indicators of sunshine
duration in the hour. Three models are fitted to the same station-hours for all injury crashes:
  temperature_only   the main model without the indicators of sunshine duration
  both               the main model
  sunshine_only      the main model without the temperature terms
The rate ratio for temperature compares two hourly temperatures 5.0 deg C apart: the 95th percentile and the median of hourly temperature in the
sample, the 75th and the 25th percentile, and 35 and 30 deg C. The rate ratios per 1 deg C below 30 deg C (the linear term) and at 30 deg C or above
(the sum of the two terms) are also reported. The distribution of the within-day range of hourly temperature (same station and day, 06:00-18:59)
is written to results/hourly_temperature_within_day.csv to show the support of these contrasts.

  python3 25_hourly_temperature_sunshine.py                     point estimates -> results/hourly_temperature_sunshine.csv, results/hourly_temperature_within_day.csv
  python3 25_hourly_temperature_sunshine.py run <seed> <reps>   cluster bootstrap (the three models are fitted to each bootstrap sample) -> results/bootstrap/mutual_seed<seed>.csv
  python3 25_hourly_temperature_sunshine.py summarize           adds the percentile intervals to results/hourly_temperature_sunshine.csv
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS, cpois
from hourly_common import load_station_hour, design, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); OUT = os.path.join(RESULTS, 'hourly_temperature_sunshine.csv'); OUT_RANGE = os.path.join(RESULTS, 'hourly_temperature_within_day.csv')
NAMES = ['part', 'full', 'precip_any', 'precip_1mm', 'precip_10mm', 'temp', 'temp_above30']           # columns of hourly_common.design(Q, False)
MODELS = {'temperature_only': ['precip_any', 'precip_1mm', 'precip_10mm', 'temp', 'temp_above30'], 'both': NAMES, 'sunshine_only': ['part', 'full', 'precip_any', 'precip_1mm', 'precip_10mm']}
OUTCOME = 'all'


def fit(Q, model, max_iter=400):
    """Main hourly model (as hourly_common.fit_cell_effects) with the covariates of `model`. Returns (coefficients by name, covariance by name, rows used, cells, iterations)."""
    Q = Q.assign(cell=station_dow_hour(Q)); Q = Q[Q.groupby('cell')[OUTCOME].transform('sum') > 0].reset_index(drop=True)
    y = Q[OUTCOME].values.astype(float); cols = MODELS[model]; X = design(Q, False)[:, [NAMES.index(c) for c in cols]]
    base = np.log(Q.volume_per_detector.values); cid = pd.factorize(Q.cell)[0]; c = np.zeros(cid.max() + 1); s = pd.factorize(Q.stratum)[0]; ny = np.bincount(s, weights=y); b = None
    for it in range(max_iter):
        bb, se, V, n = cpois(y, X, Q.stratum.values, Q.forecast_region.values, base + c[cid])
        eta = X @ bb + base + c[cid]; w = np.exp(eta - eta.max()); mu = ny[s] * w / np.bincount(s, weights=w)[s]
        c += np.log(np.bincount(cid, weights=y) / np.maximum(np.bincount(cid, weights=mu), 1e-300)); c -= c.mean()
        if b is not None and np.abs(bb - b).max() < 1e-6: break
        b = bb
    return pd.Series(bb, cols), pd.DataFrame(V, cols, cols), len(Q), int(cid.max() + 1), it


def contrasts(Q):
    """Temperature contrasts (low, high): two from the percentiles of hourly temperature, rounded to 0.1 deg C as reported, and 35 versus 30 deg C."""
    p = np.round(np.percentile(Q.temperature, [25, 50, 75, 95]), 1)
    return {'95th percentile versus median': (p[1], p[3]), '75th versus 25th percentile': (p[0], p[2]), '35 versus 30 deg C': (30.0, 35.0)}


SLOPES = {'per 1 deg C below 30 deg C': (29.0, 30.0), 'per 1 deg C at 30 deg C or above': (30.0, 31.0)}      # written as contrasts of 1 deg C


def weights(lo, hi):
    """Weights of (temp, temp_above30) for the log rate ratio of temperature `hi` versus `lo`."""
    return np.array([hi - lo, max(hi - 30, 0) - max(lo - 30, 0)])


QUANT = [('RR for 0.5 to <1.0 h of sunshine', 'part'), ('RR for the full hour of sunshine', 'full')]
arg = sys.argv[1] if len(sys.argv) > 1 else 'point'
if arg == 'point':
    Q = load_station_hour(); C = contrasts(Q); rows = []
    g = Q.groupby('stratum').temperature; mn, mx = g.min(), g.max(); rng = (mx - mn).round(2)                  # hourly temperature has a resolution of 0.05 deg C
    R = [('Station-days', len(rng)), ('Within-day range of hourly temperature, 25th percentile', np.percentile(rng, 25)), ('Within-day range of hourly temperature, median', np.median(rng)),
         ('Within-day range of hourly temperature, 75th percentile', np.percentile(rng, 75)), ('Share of station-days with a within-day range of 5.0 deg C or more', (rng >= 5.0).mean()),
         ('Share of station-days with a within-day range of 10.0 deg C or more', (rng >= 10.0).mean())]
    R += [(f'Share of station-days that include both {lo:.1f} and {hi:.1f} deg C ({k})', ((mn <= lo) & (mx >= hi)).mean()) for k, (lo, hi) in C.items()]
    R += [('Share of station-days that include both 25.0 and 35.0 deg C', ((mn <= 25) & (mx >= 35)).mean())]
    pd.DataFrame(R, columns=['quantity', 'value']).to_csv(OUT_RANGE, index=False); print(pd.DataFrame(R, columns=['quantity', 'value']).round(4).to_string())
    for model in MODELS:
        b, V, n, cells, it = fit(Q, model); print(model, n, cells, it, b.round(4).to_dict(), flush=True)
        for label, name in QUANT:
            if name in b: rows.append(dict(model=model, quantity=label, station_hours=n, fixed_effects=cells, iterations=it, estimate=np.exp(b[name]),
                                           lo_robust=np.exp(b[name] - 1.96 * np.sqrt(V.loc[name, name])), hi_robust=np.exp(b[name] + 1.96 * np.sqrt(V.loc[name, name]))))
        if 'temp' in b:
            for k, (lo, hi) in {**C, **SLOPES}.items():
                v = weights(lo, hi); e = v @ b[['temp', 'temp_above30']].values; sd = np.sqrt(v @ V.loc[['temp', 'temp_above30'], ['temp', 'temp_above30']].values @ v)
                rows.append(dict(model=model, quantity=f'RR for hourly temperature, {k}', temperature_low=lo, temperature_high=hi, station_hours=n, fixed_effects=cells, iterations=it,
                                 estimate=np.exp(e), lo_robust=np.exp(e - 1.96 * sd), hi_robust=np.exp(e + 1.96 * sd)))
    T = pd.DataFrame(rows); T.to_csv(OUT, index=False); print(T.round(4).to_string())
elif arg == 'run':
    seed, R = int(sys.argv[2]), int(sys.argv[3]); Q = load_station_hour(); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        B = resample(Q, rng); row = dict(seed=seed, replicate=r + 1)
        for model in MODELS:
            b = fit(B, model)[0]; row.update({f'{model}__{name}': b[name] for name in ('part', 'full', 'temp', 'temp_above30') if name in b})
        out.append(row); print(r + 1, np.exp(row['both__full']).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'mutual_seed{seed}.csv'), index=False)
else:
    T = pd.read_csv(OUT); fs = sorted(glob.glob(os.path.join(BOOT, 'mutual_seed*.csv'))); D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    for c_ in ('replicates', 'lo_bootstrap', 'hi_bootstrap'): T[c_] = np.nan
    for i, r in T.iterrows():
        name = dict(QUANT).get(r.quantity)
        x = D[f'{r.model}__{name}'] if name else D[[f'{r.model}__temp', f'{r.model}__temp_above30']].values @ weights(r.temperature_low, r.temperature_high)
        T.loc[i, 'replicates'] = len(D); T.loc[i, 'lo_bootstrap'], T.loc[i, 'hi_bootstrap'] = np.exp(np.percentile(x, [2.5, 97.5]))
    T.to_csv(OUT, index=False); print(T.round(4).to_string())
