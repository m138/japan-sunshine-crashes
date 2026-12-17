"""Hourly analysis: rate ratios of the two categories of sunshine duration in the hour (Supplementary Table 4).

The main hourly model (20_hourly_analysis.py: station x day strata, station x day of the week x hour fixed effects, traffic volume offset)
contains two indicators of sunshine duration in the hour, 0.5 to <1.0 h and the full hour (reference: <0.5 h). The main text reports the
full hour. This script reports both categories for all injury crashes and for collisions between four-wheeled vehicles, with the numbers
of station-hours and crashes in each category, the contrast between the two categories (full hour versus 0.5 to <1.0 h), and the cluster bootstrap for both coefficients.

  python3 24_hourly_sunshine_categories.py                           point estimates -> results/hourly_sunshine_categories.csv
  python3 24_hourly_sunshine_categories.py run <outcome> <seed> <reps>   cluster bootstrap -> results/bootstrap/categories_<outcome>_seed<seed>.csv
  python3 24_hourly_sunshine_categories.py summarize                 adds the percentile intervals to results/hourly_sunshine_categories.csv
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS
from hourly_common import load_station_hour, fit_cell_effects, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); OUT = os.path.join(RESULTS, 'hourly_sunshine_categories.csv')
CONTRAST = '1.0 h versus 0.5 to <1.0 h'
CAT = [('<0.5 h', lambda s: s < 0.5), ('0.5 to <1.0 h', lambda s: (s >= 0.5) & (s < 1.0)), ('1.0 h', lambda s: s >= 1.0)]

arg = sys.argv[1] if len(sys.argv) > 1 else 'point'
if arg == 'point':
    Q = load_station_hour(); rows = []
    for o in ['all', 'four_wheel_collision']:
        b, se, n, cells, it = fit_cell_effects(Q, o, station_dow_hour)
        U = Q[Q.groupby(station_dow_hour(Q))[o].transform('sum') > 0]                      # station-hours used in the estimation
        for k, (label, f) in enumerate(CAT):
            m = f(U.sunshine.values); j = k - 1                                           # coefficient 0: 0.5 to <1.0 h, coefficient 1: full hour
            rows.append(dict(outcome=o, sunshine_in_hour=label, eligible_station_hours=int(f(Q.sunshine.values).sum()), station_hours_used=int(m.sum()), events=int(U[o].values[m].sum()),
                             rr=1.0 if k == 0 else np.exp(b[j]), lo_robust=np.nan if k == 0 else np.exp(b[j] - 1.96 * se[j]), hi_robust=np.nan if k == 0 else np.exp(b[j] + 1.96 * se[j])))
        rows.append(dict(outcome=o, sunshine_in_hour=CONTRAST, rr=np.exp(b[1] - b[0])))          # interval from the bootstrap only
    T = pd.DataFrame(rows); T.to_csv(OUT, index=False); print(T.round(4).to_string())
elif arg == 'run':
    o, seed, R = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); Q = load_station_hour(); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        b = fit_cell_effects(resample(Q, rng), o, station_dow_hour)[0]
        out.append(dict(outcome=o, seed=seed, replicate=r + 1, log_rr_part=b[0], log_rr_full=b[1])); print(r + 1, np.exp(b[:2]).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'categories_{o}_seed{seed}.csv'), index=False)
else:
    T = pd.read_csv(OUT)
    for c_ in ('replicates', 'lo_bootstrap', 'hi_bootstrap'): T[c_] = np.nan
    for o in T.outcome.unique():
        fs = sorted(glob.glob(os.path.join(BOOT, f'categories_{o}_seed*.csv')))
        if not fs: continue
        D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
        D['log_contrast'] = D.log_rr_full - D.log_rr_part
        for label, col in [('0.5 to <1.0 h', 'log_rr_part'), ('1.0 h', 'log_rr_full'), (CONTRAST, 'log_contrast')]:
            m = (T.outcome == o) & (T.sunshine_in_hour == label)
            T.loc[m, 'replicates'] = len(D); T.loc[m, 'lo_bootstrap'], T.loc[m, 'hi_bootstrap'] = np.exp(np.percentile(D[col], [2.5, 97.5]))
    T.to_csv(OUT, index=False); print(T.round(4).to_string())
