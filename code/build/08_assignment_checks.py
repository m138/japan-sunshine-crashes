"""Checks of the assignment of crashes to weather stations in the daily analysis (Supplementary Tables 1b and 1d).

The datasets in data/ hold counts by station and day, so this script needs the crash table made by step 04 (work/crashes.parquet).
Each crash of April-September is assigned as in step 06: to the nearest station that is eligible in that year, with the same plane
approximation. The eligible stations of a year are the stations with rows of the period apr_sep in data/station_day.csv.gz in that year.
The script stops if the counts by station and day differ from the columns `all` and `four_wheel_collision` of the dataset.

1  Distance. The distance between each crash and its station is computed as the great-circle distance, and the models of the main
   analysis (10_daily_analysis.py: categories of sunshine duration, and the rate ratio per 1 h of sunshine) are fitted to the crashes
   within 20, 15, 10 and 5 km of the station. The station-days, strata, covariates and knots are those of the main analysis.
2  Weather recorded by the police. For the daytime crashes of the main analysis (the police code for day and night; daytime is from
   sunrise to sunset), the weather recorded at the time of the crash (clear, cloudy, rain, fog or snow) is tabulated by category of
   sunshine duration of the day at the station.

Output: results/distance_sensitivity.csv (rate ratios), results/distance_distribution.csv (distribution of the distance among the
crashes of the main analysis) and results/recorded_weather_by_sunshine.csv. Not run by run_all.sh, because the crash records are
not included in this repository.
"""
import os, sys
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from common import RESULTS, SUN_CUTS, SUN_LABELS, main_sample, load_station_day, fit_sunshine
WORK = os.path.join(HERE, '..', '..', 'work')
LIMITS = [20, 15, 10, 5]                                                         # km
OUTCOMES = ['all', 'four_wheel_collision']

st = pd.read_csv(os.path.join(HERE, 'jma_stations.csv'), dtype=str); st['station_id'] = st.kind + st.block
st = st.drop_duplicates('station_id'); st[['lat', 'lon']] = st[['lat', 'lon']].astype(float)
xy = lambda lat, lon: np.c_[lon * np.cos(np.radians(35)), lat] * 111.0          # km, plane approximation (as in step 06)


def great_circle(lat1, lon1, lat2, lon2):
    """Great-circle distance in km (haversine formula, mean Earth radius)."""
    p1, p2 = np.radians(lat1), np.radians(lat2); dl = np.radians(lon2 - lon1)
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(h))


# crashes of April-September, assigned to the nearest eligible station of the year as in step 06
A = pd.read_parquet(os.path.join(WORK, 'crashes.parquet')); A = A[A.y.between(2019, 2025) & A.m.isin([4, 5, 6, 7, 8, 9])]
P = load_station_day('apr_sep'); eligible = P.groupby('year').station_id.unique()
out = []
for y, g in A.groupby('y'):
    gs = st[st.station_id.isin(eligible[y])].reset_index(drop=True); assert len(gs) == len(eligible[y])
    _, i = cKDTree(xy(gs.lat.values, gs.lon.values)).query(xy(g.lat.values, g.lon.values))
    out.append(g.assign(station_id=gs.station_id.values[i], distance_km=great_circle(g.lat.values, g.lon.values, gs.lat.values[i], gs.lon.values[i])))
A = pd.concat(out)
four_wheel = lambda k: k.isin(['01', '02', '03', '04', '05', '07', '11', '12', '13', '14', '17'])
A['four_wheel_collision'] = (four_wheel(A.kindA) & four_wheel(A.kindB)).astype(int); A['all'] = 1

# check: the counts by station and day are those of the dataset
C = A.groupby(['station_id', 'date'])[OUTCOMES].sum().add_suffix('_rebuilt')
Q = P.merge(C, left_on=['station_id', 'date'], right_index=True, how='left').fillna({o + '_rebuilt': 0 for o in OUTCOMES})
for o in OUTCOMES: assert (Q[o] == Q[o + '_rebuilt']).all(), o
print('crashes of April-September', len(A), '| on the station-days of the dataset', int(Q['all'].sum()), '| the counts by station and day are identical to data/station_day.csv.gz', flush=True)

# 1 crashes of the main analysis (May-September, station-days with complete covariates) and their distance to the station
M0, K = main_sample(); M0 = M0[M0.month >= 5].reset_index(drop=True)
B = A.merge(M0[['station_id', 'date', 'sunshine']], on=['station_id', 'date']); assert len(B) == M0['all'].sum()
d = B.distance_km.values
D = [('crashes', len(B))] + [(f'distance_km_p{q}', np.percentile(d, q)) for q in (25, 50, 75, 90, 95, 99)] + [('distance_km_max', d.max())]
D += [(f'share_within_{k}_km', (d <= k).mean()) for k in LIMITS[::-1]]
# Nagano Prefecture (code 48 of the police records) has no station at 300 m or lower: its crashes are assigned to stations of neighboring prefectures
ng = (B.pref == '48').values; assert not st.set_index('station_id').loc[B.station_id[ng].unique(), 'prec'].eq('48').any()
D += [('crashes_nagano', ng.sum()), ('share_nagano', ng.mean()), ('distance_km_p50_nagano', np.median(d[ng])), ('crashes_beyond_20_km', (d > 20).sum()), ('crashes_beyond_20_km_nagano', (d[ng] > 20).sum())]
pd.DataFrame(D, columns=['statistic', 'value']).to_csv(os.path.join(RESULTS, 'distance_distribution.csv'), index=False)
print('\n'.join(f'{k:22s} {v:.4f}' for k, v in D), flush=True)

# models of the main analysis, with the crashes limited by distance
rows = []
for lim in [None] + LIMITS:
    b = B if lim is None else B[B.distance_km <= lim]
    M = M0.drop(columns=OUTCOMES).merge(b.groupby(['station_id', 'date'])[OUTCOMES].sum(), left_on=['station_id', 'date'], right_index=True, how='left')
    M[OUTCOMES] = M[OUTCOMES].fillna(0).astype(int)
    for o in OUTCOMES:
        for r in fit_sunshine(M, o, K, form='categories') + fit_sunshine(M, o, K, form='per_hour'):
            rows.append(dict(limit_km='none' if lim is None else lim, outcome=o, events=r['events'], share_of_crashes=r['events'] / M0[o].sum(), stations=r['stations'],
                             station_days=r['station_days'], sunshine=r['sunshine'], rr=r['rr'], lo=r['lo'], hi=r['hi']))
        a, c = rows[-1], rows[-2]
        print(f"limit {str(a['limit_km']):>4s} km | {o:20s} | crashes {a['events']:7d} ({100 * a['share_of_crashes']:5.1f}%) | stations {a['stations']} | "
              f"per 1 h {a['rr']:.4f} ({a['lo']:.4f}-{a['hi']:.4f}) | 11 h or more {c['rr']:.3f} ({c['lo']:.3f}-{c['hi']:.3f})", flush=True)
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'distance_sensitivity.csv'), index=False)

# 2 weather recorded by the police at the time of the crash, by category of sunshine duration of the day at the station
WEATHER = {'1': 'clear', '2': 'cloudy', '3': 'rain', '4': 'fog', '5': 'snow'}     # clear: cloud cover of about 80% or less; cloudy: about 80% or more
D = B[B.daynight.isin(['11', '12', '13'])]                                        # daytime: from sunrise to sunset
T = pd.crosstab(pd.cut(D.sunshine, SUN_CUTS, right=False, labels=SUN_LABELS), D.weather.map(WEATHER)).reindex(columns=list(WEATHER.values()), fill_value=0)
assert T.values.sum() == len(D)
T.insert(0, 'daytime_crashes', T.sum(axis=1))
for w in WEATHER.values(): T['share_' + w] = T[w] / T.daytime_crashes
T.rename_axis('sunshine').reset_index().to_csv(os.path.join(RESULTS, 'recorded_weather_by_sunshine.csv'), index=False)
print('daytime crashes of the main analysis', len(D), 'of', len(B))
print((100 * T[['share_' + w for w in WEATHER.values()]]).round(1).to_string(), flush=True)
