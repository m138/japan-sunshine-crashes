"""Shared functions for the hourly analysis within the same station and day (40 meteorological observatories, July-August, hours 06-18)."""
import os
import numpy as np
import pandas as pd
from common import DATA, cpois


def load_station_hour():
    """Station-hours with traffic volume data (the sample of the hourly analysis)."""
    Q = pd.read_csv(os.path.join(DATA, 'station_hour.csv.gz'), dtype={'station_id': str, 'forecast_region': str}, parse_dates=['date'])
    Q = Q[Q.traffic_volume > 0].sort_values(['station_id', 'date', 'hour']).reset_index(drop=True)
    Q['volume_per_detector'] = Q.traffic_volume / Q.n_detectors; Q['dow'] = Q.date.dt.dayofweek
    Q['stratum'] = Q.station_id + '_' + Q.date.dt.strftime('%Y-%m-%d')                     # station x day
    return Q


def design(Q, hour_effects=True, evening=False):
    """Columns: [0] 0.5 to <1.0 h of sunshine, [1] full hour of sunshine (reference: <0.5 h), precipitation in the hour (>0, >=1, >=10 mm),
    optional fixed effects for hour, temperature (linear term and the part above 30 deg C).
    evening=True: columns [0] full hour, [1] full hour x 16:00-18:59, [2] 0.5 to <1.0 h, [3] 0.5 to <1.0 h x 16:00-18:59."""
    s = Q.sunshine.values; full = s >= 1.0; part = (s >= 0.5) & (s < 1.0); eve = Q.hour.isin([16, 17, 18]).values
    X = [full, full & eve, part, part & eve] if evening else [part, full]
    X += [Q.precip > 0, Q.precip >= 1, Q.precip >= 10]
    if hour_effects: X += [Q.hour == h for h in range(7, 19)]
    X = np.column_stack([np.asarray(x, float) for x in X])
    return np.hstack([X, np.c_[Q.temperature.values, np.clip(Q.temperature.values - 30, 0, None)]])


def fit_direct(Q, outcome, volume=True, evening=False):
    """Model with fixed effects for hour (common to all stations). Returns (coefficients, standard errors, covariance)."""
    X = design(Q, True, evening); keep = X.std(0) > 0; keep[:4 if evening else 2] = True
    y = Q.volume_per_detector.values if outcome == 'volume_per_detector' else Q[outcome].values
    b, se, V, n = cpois(y, X[:, keep], Q.stratum.values, Q.forecast_region.values, np.log(Q.volume_per_detector.values) if volume else None)
    return b, se, V


def fit_cell_effects(Q, outcome, cell, volume=True, evening=False, max_iter=60):
    """Model with fixed effects for the cells given by `cell` (for example station x day of the week x hour).

    The station x day strata are removed by conditioning. The cell effects are updated in turn with the conditional Poisson regression
    (each effect is moved by the log of observed / expected crashes in the cell) until the coefficients change by less than 1e-6.
    Cells without crashes carry no information and are dropped. Returns (coefficients, standard errors, rows used, cells, iterations)."""
    Q = Q.assign(cell=cell(Q)); Q = Q[Q.groupby('cell')[outcome].transform('sum') > 0].reset_index(drop=True)
    y = Q[outcome].values.astype(float); X = design(Q, False, evening)
    base = np.log(Q.volume_per_detector.values) if volume else np.zeros(len(Q))
    cid = pd.factorize(Q.cell)[0]; c = np.zeros(cid.max() + 1); s = pd.factorize(Q.stratum)[0]; ny = np.bincount(s, weights=y); b = None
    for it in range(max_iter):
        bb, se, V, n = cpois(y, X, Q.stratum.values, Q.forecast_region.values, base + c[cid])
        eta = X @ bb + base + c[cid]; w = np.exp(eta - eta.max()); mu = ny[s] * w / np.bincount(s, weights=w)[s]
        c += np.log(np.bincount(cid, weights=y) / np.maximum(np.bincount(cid, weights=mu), 1e-300)); c -= c.mean()
        if b is not None and np.abs(bb - b).max() < 1e-6: break
        b = bb
    return bb, se, len(Q), int(cid.max() + 1), it


station_hour = lambda Q: Q.station_id + '_' + Q.hour.astype(str)
station_dow_hour = lambda Q: Q.station_id + '_' + Q.dow.astype(str) + '_' + Q.hour.astype(str)


def resample(Q, rng):
    """One cluster bootstrap sample: forecast regions drawn with replacement; each drawn copy is treated as a separate region with its own stations."""
    regions = Q.forecast_region.unique(); pick = rng.choice(regions, len(regions), replace=True)
    B = pd.concat([Q[Q.forecast_region == r].assign(station_id=lambda x, i=i: x.station_id + f'#{i}', forecast_region=lambda x, i=i: x.forecast_region + f'#{i}')
                   for i, r in enumerate(pick)], ignore_index=True)
    B['stratum'] = B.station_id + '_' + B.date.dt.strftime('%Y-%m-%d'); return B
