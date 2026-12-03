"""Build data/station_hour.csv.gz (40 meteorological observatories, July-August 2019-2025, hours 06-18).

Inputs (in work/): weather_hourly.parquet (step 03), jartic/hourly_YYYY_MM.csv.gz (step 05), crashes.parquet (step 04),
weather_daily_apr_sep.parquet (step 02) and stations.csv.

Hour h means h:00-h:59. In the JMA table of hourly values, the row for "h + 1 o'clock" holds the sunshine duration and the precipitation of
the 1 h before the time shown, so these are taken from the next row; temperature is the mean of the values on the hour at h and at h + 1.
Traffic volume: detectors with 276 or more 5-min values on the day and with valid days on at least 95% of the days of the month; each
second-order grid cell is assigned to the nearest of the 40 observatories within 20 km of the center of the cell.
Crashes are assigned to the nearest station that is eligible in that year (at least 90% of the daily maximum and minimum temperatures in
May-September), as in the daily data, and the crashes assigned to the 40 observatories are kept.
"""
import glob, os
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); WORK = os.path.join(ROOT, 'work'); DATA = os.path.join(ROOT, 'data')
xy = lambda lat, lon: np.c_[lon * np.cos(np.radians(35)), lat] * 111.0
st = pd.read_csv(f'{WORK}/stations.csv', dtype=str); st['station_id'] = st.kind + st.block
st = st.drop_duplicates('station_id').reset_index(drop=True); st[['lat', 'lon']] = st[['lat', 'lon']].astype(float)

# hourly weather
H = pd.read_parquet(f'{WORK}/weather_hourly.parquet').rename(columns={'sid': 'station_id', 'h': 'hour'}).sort_values(['station_id', 'date', 'hour'])
g = H.groupby(['station_id', 'date'])
H['precip'] = g.prh.shift(-1); H['sunshine'] = g.sun.shift(-1); H['temperature'] = (H.temp + g.temp.shift(-1)) / 2
H = H[H.hour.between(6, 18)].dropna(subset=['temperature', 'precip', 'sunshine'])
obs = st[st.station_id.isin(H.station_id.unique())].reset_index(drop=True)

# hourly traffic volume
T = []
for f in sorted(glob.glob(f'{WORK}/jartic/hourly_*.csv.gz')):
    d = pd.read_csv(f, dtype={'src': str, 'pt': str, 'mesh': str}); d = d[d.n.between(276, 288)]
    d['detector'] = d.src + '_' + d.pt; n = d.groupby('detector').date.nunique(); T.append(d[d.detector.isin(n[n >= 0.95 * d.date.nunique()].index)])
T = pd.concat(T); T['mesh'] = T.mesh.str.zfill(6)
m = T[['mesh']].drop_duplicates()                                             # center of the second-order grid cell
m['lat'] = m.mesh.str[:2].astype(int) / 1.5 + m.mesh.str[4].astype(int) * 5 / 60 + 2.5 / 60
m['lon'] = m.mesh.str[2:4].astype(int) + 100 + m.mesh.str[5].astype(int) * 7.5 / 60 + 3.75 / 60
dist, i = cKDTree(xy(obs.lat.values, obs.lon.values)).query(xy(m.lat.values, m.lon.values)); m['station_id'] = obs.station_id.values[i]; m = m[dist <= 20]
T = T.merge(m[['mesh', 'station_id']], on='mesh'); hours = [f'h{h:02d}' for h in range(24)]
G = T.groupby(['station_id', 'date'])[hours].sum().reset_index().melt(id_vars=['station_id', 'date'], var_name='hour', value_name='traffic_volume')
G['hour'] = G.hour.str[1:].astype(int)
G = G.merge(T.groupby(['station_id', 'date']).detector.nunique().rename('n_detectors').reset_index(), on=['station_id', 'date']); G['date'] = pd.to_datetime(G.date)

# crashes
w = pd.read_parquet(f'{WORK}/weather_daily_apr_sep.parquet'); w = w[w.month.between(5, 9)]; w['station_id'] = w.kind + w.block
ok = w.groupby(['station_id', 'year']).apply(lambda q: (q.tmin.notna() & q.tmax.notna()).mean(), include_groups=False).rename('c').reset_index(); ok = ok[ok.c >= 0.9]
a = pd.read_parquet(f'{WORK}/crashes.parquet'); a = a[a.m.isin([7, 8]) & a.y.between(2019, 2025) & a.h.between(6, 18)]; out = []
for y, q in a.groupby('y'):
    gs = st[st.station_id.isin(ok[ok.year == y].station_id)].reset_index(drop=True)
    _, i = cKDTree(xy(gs.lat.values, gs.lon.values)).query(xy(q.lat.values, q.lon.values)); out.append(q.assign(station_id=gs.station_id.values[i]))
a = pd.concat(out); a = a[a.station_id.isin(obs.station_id)]
four_wheel = lambda k: k.isin(['01', '02', '03', '04', '05', '07', '11', '12', '13', '14', '17'])
a['four_wheel_collision'] = four_wheel(a.kindA) & four_wheel(a.kindB)
C = a.groupby(['station_id', 'date', 'h']).agg(all=('h', 'size'), four_wheel_collision=('four_wheel_collision', 'sum')).reset_index().rename(columns={'h': 'hour'})

Q = H.merge(C, on=['station_id', 'date', 'hour'], how='left').fillna({'all': 0, 'four_wheel_collision': 0})
Q = Q.merge(ok.assign(e=1)[['station_id', 'year', 'e']], left_on=['station_id', Q.date.dt.year], right_on=['station_id', 'year'])   # station-years eligible in the daily data
Q = Q.merge(G, on=['station_id', 'date', 'hour'], how='left')
Q = Q.merge(st[['station_id', 'prec']].rename(columns={'prec': 'forecast_region'}), on='station_id').sort_values(['station_id', 'date', 'hour'])
Q['date'] = Q.date.dt.strftime('%Y-%m-%d')
for c in ('all', 'four_wheel_collision', 'traffic_volume', 'n_detectors'): Q[c] = Q[c].round().astype('Int64')
cols = ['station_id', 'forecast_region', 'date', 'hour', 'sunshine', 'precip', 'temperature', 'all', 'four_wheel_collision', 'traffic_volume', 'n_detectors']
Q[cols].to_csv(f'{DATA}/station_hour.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})
v = Q[Q.traffic_volume > 0]
print('station-hours', len(Q), 'crashes', int(Q['all'].sum()), '; with traffic volume', len(v), 'crashes', int(v['all'].sum()), 'collisions between four-wheeled vehicles', int(v.four_wheel_collision.sum()), 'stations', v.station_id.nunique())
