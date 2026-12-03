"""Hourly analysis within the same station and day (Results, third section; Fig. 3).

Point estimates of the rate ratio comparing hours with full sunshine with hours with less than 30 min of sunshine. The confidence intervals of
the models with station x day of the week x hour fixed effects come from the cluster bootstrap (21_hourly_bootstrap.py); the intervals in this
file are the cluster-robust intervals of the last iteration and do not include the estimation error of the fixed effects.
Output: results/hourly.csv, results/hourly_evening.csv.
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS
from hourly_common import load_station_hour, design, fit_direct, fit_cell_effects, station_hour, station_dow_hour
from common import cpois

Q = load_station_hour()
print('station-hours', len(Q), 'injury crashes', int(Q['all'].sum()), 'stations', Q.station_id.nunique(), 'forecast regions', Q.forecast_region.nunique())
rows = []


def add(model, outcome, volume, b, se, n=len(Q), cells=13, i=1):
    rows.append(dict(model=model, outcome=outcome, traffic_volume_offset=volume, station_hours=n, events=int(Q[outcome].sum()) if outcome in Q else np.nan, fixed_effects=cells,
                     rr=np.exp(b[i]), lo_robust=np.exp(b[i] - 1.96 * se[i]), hi_robust=np.exp(b[i] + 1.96 * se[i])))
    print(model, outcome, volume, round(rows[-1]['rr'], 4), round(rows[-1]['lo_robust'], 4), round(rows[-1]['hi_robust'], 4), flush=True)


for o in ['all', 'four_wheel_collision']:
    for volume in (False, True):
        b, se, V = fit_direct(Q, o, volume); add('Fixed effects for hour', o, volume, b, se)
    b, se, n, cells, it = fit_cell_effects(Q, o, station_hour); add('Fixed effects for station x hour', o, True, b, se, n, cells)
    for volume in (False, True):
        b, se, n, cells, it = fit_cell_effects(Q, o, station_dow_hour, volume); add('Fixed effects for station x day of week x hour', o, volume, b, se, n, cells)

# check of the iterative estimate: station x hour fixed effects entered directly as dummy variables (one hour dropped per station)
D = pd.get_dummies(station_hour(Q)); D = D.loc[:, [c for c in D.columns if not c.endswith('_6')]].values.astype(float)
X = np.hstack([design(Q, hour_effects=False), D])
b, se, V, n = cpois(Q['all'].values, X, Q.stratum.values, Q.forecast_region.values, np.log(Q.volume_per_detector.values)); del X, D
add('Fixed effects for station x hour, dummy variables', 'all', True, b, se, cells=520)

# traffic volume itself: ratio of the volume per detector in hours with full sunshine to hours with less than 30 min of sunshine
b, se, V = fit_direct(Q, 'volume_per_detector', volume=False); add('Traffic volume ratio (fixed effects for hour)', 'volume_per_detector', False, b, se)
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'hourly.csv'), index=False)

# exploratory: one interaction between full sunshine and 16:00-18:59
rows = []
b, se, V = fit_direct(Q, 'all', evening=True)
est = lambda v: (np.exp(v @ b), np.exp(v @ b - 1.96 * np.sqrt(v @ V @ v)), np.exp(v @ b + 1.96 * np.sqrt(v @ V @ v)))
z = np.zeros(len(b)); day = z.copy(); day[0] = 1; eve = z.copy(); eve[:2] = 1; ratio = z.copy(); ratio[1] = 1
for name, v in [('06:00-15:59', day), ('16:00-18:59', eve), ('Ratio of rate ratios', ratio)]:
    r = est(v); rows.append(dict(model='Fixed effects for hour', quantity=name, estimate=r[0], lo_robust=r[1], hi_robust=r[2]))
bf = fit_cell_effects(Q, 'all', station_dow_hour, evening=True)[0]
for name, e in [('06:00-15:59', bf[0]), ('16:00-18:59', bf[0] + bf[1]), ('Ratio of rate ratios', bf[1])]:
    rows.append(dict(model='Fixed effects for station x day of week x hour', quantity=name, estimate=np.exp(e)))
print(pd.DataFrame(rows).round(4).to_string())
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'hourly_evening.csv'), index=False)
