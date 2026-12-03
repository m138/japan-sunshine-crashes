"""Rate ratio per 1 h of sunshine by prefecture of the weather station, and the data of the maps (README and docs/index.html).

The model is the per-hour model of 10_daily_analysis.py (May-September, linear term of sunshine duration and an indicator of days
with 0 h), fitted to the stations of each prefecture. The 14 forecast regions of Hokkaido are one group. Standard errors are
cluster-robust with stations as clusters. Nagano has no station at an elevation of 300 m or lower, so it has no estimate; crashes
there are assigned to the nearest stations in the neighboring prefectures. These estimates are not reported in the manuscript.
Output: results/prefecture_per_hour.csv and docs/map_data.json.
"""
import json, os
import pandas as pd
from common import RESULTS, main_sample, fit_sunshine

PREF = {1: 'Hokkaido', 31: 'Aomori', 32: 'Akita', 33: 'Iwate', 34: 'Miyagi', 35: 'Yamagata', 36: 'Fukushima', 40: 'Ibaraki', 41: 'Tochigi',
        42: 'Gunma', 43: 'Saitama', 44: 'Tokyo', 45: 'Chiba', 46: 'Kanagawa', 48: 'Nagano', 49: 'Yamanashi', 50: 'Shizuoka', 51: 'Aichi',
        52: 'Gifu', 53: 'Mie', 54: 'Niigata', 55: 'Toyama', 56: 'Ishikawa', 57: 'Fukui', 60: 'Shiga', 61: 'Kyoto', 62: 'Osaka', 63: 'Hyogo',
        64: 'Nara', 65: 'Wakayama', 66: 'Okayama', 67: 'Hiroshima', 68: 'Shimane', 69: 'Tottori', 71: 'Tokushima', 72: 'Kagawa',
        73: 'Ehime', 74: 'Kochi', 81: 'Yamaguchi', 82: 'Fukuoka', 83: 'Oita', 84: 'Nagasaki', 85: 'Saga', 86: 'Kumamoto', 87: 'Miyazaki',
        88: 'Kagoshima', 91: 'Okinawa'}
OUTCOMES = ['all', 'bicycle', 'motorcycle']

A, K = main_sample(); M = A[A.month >= 5].copy()
M['pref'] = M.forecast_region.astype(int).where(M.forecast_region.astype(int) > 24, 1)
region = M.forecast_region.copy(); M['forecast_region'] = M.station_id            # clusters: stations
rows = []
for p, Q in M.groupby('pref'):
    for oc in OUTCOMES:
        r = fit_sunshine(Q, oc, K, form='per_hour')[0]; rows.append(dict(prefecture=PREF[p], code=p, **r))
R = pd.DataFrame(rows).drop(columns='sunshine')
R.to_csv(os.path.join(RESULTS, 'prefecture_per_hour.csv'), index=False)
print(R[R.outcome == 'all'].rr.describe())

M['forecast_region'] = region
N = pd.read_csv(os.path.join(RESULTS, 'daily_per_hour.csv')); N = N[N.analysis == 'May-September, per 1 h of sunshine'].set_index('outcome')
S = pd.read_csv(os.path.join(os.path.dirname(RESULTS), 'data', 'stations.csv')).set_index('station_id')
g = M.groupby('station_id'); T = g[OUTCOMES].sum().join(g.sunshine.mean().rename('sun')).join(g.pref.first()).join(S)
T = T[T['all'] > 0].sort_values('all', ascending=False)
est = lambda d: {oc: [round(float(d.loc[oc, c]), 4) for c in ('rr', 'lo', 'hi')] for oc in OUTCOMES if oc in d.index}
out = dict(national=dict(est=est(N), crashes={oc: int(M[oc].sum()) for oc in OUTCOMES}, stations=int(len(T))),
           prefectures={PREF[p]: dict(est=est(d.set_index('outcome')), crashes=int(d.events.iloc[0]), stations=int(d.stations.iloc[0]))
                        for p, d in R.groupby('code')},
           stations=[dict(id=i, n=r.name_ja, p=PREF[int(r.pref)], lat=round(r.latitude, 4), lon=round(r.longitude, 4), el=r.elevation_m,
                          c=[int(r['all']), int(r.bicycle), int(r.motorcycle)], sun=round(r.sun, 2)) for i, r in T.iterrows()])
json.dump(out, open(os.path.join(os.path.dirname(RESULTS), 'docs', 'map_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('stations', len(T), 'prefectures', R.code.nunique())
