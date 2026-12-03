"""Cluster bootstrap for the hourly models with station x day of the week x hour fixed effects (Fig. 3, Results, third section).

The 34 forecast regions are resampled with replacement, and the fixed effects are estimated again in each replicate.

  python3 21_hourly_bootstrap.py run <model> <seed> <replicates>    writes results/bootstrap/<model>_seed<seed>.csv
  python3 21_hourly_bootstrap.py summarize                          writes results/hourly_bootstrap_intervals.csv from all files in results/bootstrap/

Models: all (all injury crashes, traffic volume offset), four_wheel_collision (traffic volume offset), all_no_volume, evening (interaction).
One replicate takes about 10-20 s on one core. The replicates were computed in several parallel runs, each with its own seed; a run with a
given seed always produces the same sequence, so each file in results/bootstrap/ can be reproduced with the seed and the number of replicates
in its name and header (see README.md for the list of runs).
"""
import glob, os, sys
import numpy as np
import pandas as pd
from common import RESULTS
from hourly_common import load_station_hour, fit_cell_effects, station_dow_hour, resample
BOOT = os.path.join(RESULTS, 'bootstrap'); os.makedirs(BOOT, exist_ok=True)
MODELS = {'all': dict(outcome='all', volume=True), 'four_wheel_collision': dict(outcome='four_wheel_collision', volume=True),
          'all_no_volume': dict(outcome='all', volume=False), 'evening': dict(outcome='all', volume=True, evening=True)}

if sys.argv[1] == 'run':
    model, seed, R = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); Q = load_station_hour(); rng = np.random.default_rng(seed); out = []
    for r in range(R):
        b = fit_cell_effects(resample(Q, rng), cell=station_dow_hour, **MODELS[model])[0]
        # evening: b[0] = log RR at 06:00-15:59, b[1] = log of the ratio of RRs; other models: b[1] = log RR of full sunshine
        out.append(dict(model=model, seed=seed, replicate=r + 1, **({'log_rr_06_15': b[0], 'log_ratio': b[1]} if model == 'evening' else {'log_rr': b[1]})))
        print(r + 1, np.exp(b[1]).round(4), flush=True)
        pd.DataFrame(out).to_csv(os.path.join(BOOT, f'{model}_seed{seed}.csv'), index=False)
else:
    rows = []
    for model in MODELS:
        fs = sorted(glob.glob(os.path.join(BOOT, f'{model}_seed*.csv')), key=lambda f: int(f.split('seed')[-1][:-4]))
        if not fs: continue
        D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); pct = lambda x: np.exp(np.percentile(x, [2.5, 97.5]))
        if model == 'evening':
            for name, x in [('RR at 06:00-15:59', D.log_rr_06_15), ('RR at 16:00-18:59', D.log_rr_06_15 + D.log_ratio), ('Ratio of rate ratios', D.log_ratio)]:
                rows.append(dict(model=model, quantity=name, replicates=len(D), lo=pct(x)[0], hi=pct(x)[1]))
        else:
            for n in sorted({1000, len(D)}):
                if n <= len(D): rows.append(dict(model=model, quantity='RR of full sunshine', replicates=n, lo=pct(D.log_rr[:n])[0], hi=pct(D.log_rr[:n])[1]))
    R = pd.DataFrame(rows); print(R.round(4).to_string()); R.to_csv(os.path.join(RESULTS, 'hourly_bootstrap_intervals.csv'), index=False)
