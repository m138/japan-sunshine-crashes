"""Build data/station_day.csv.gz and data/stations.csv.

Inputs (in work/, made by steps 01-05):
  crashes.parquet                 one row per injury crash (date, hour, coordinates, party types, age of the primary party, deaths)
  weather_daily_apr_sep.parquet   JMA daily values, April-September 2019-2025
  weather_daily_oct.parquet       JMA daily values, October
  weather_daily_oct_mar.parquet   JMA daily values, October-March, with snowfall and snow depth
  stations.csv                    JMA station list (forecast region, type, block number, name, coordinates, elevation)
  station_day_volume.parquet      traffic volume by station and day (step 05)

The data were retrieved and analyzed period by period, and each period keeps its own set of eligible stations:
a station is eligible in a year when at least 90% of its daily maximum and minimum temperatures are available in the
months of the period. Each crash is assigned to the nearest eligible station of that year (no upper limit on distance).
Periods: apr_sep (April-September; the main analysis uses May-September), oct, and nov, dec, jan, feb, mar (one month each).
The previous day's temperature is taken within the weather table of the period, so it is missing on 1 April.
"""
import os, sys
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); WORK = os.path.join(ROOT, 'work'); DATA = os.path.join(ROOT, 'data')

st = pd.read_csv(f'{WORK}/stations.csv', dtype=str); st['station_id'] = st.kind + st.block
st = st.drop_duplicates('station_id'); st[['lat', 'lon', 'h']] = st[['lat', 'lon', 'h']].astype(float)
xy = lambda lat, lon: np.c_[lon * np.cos(np.radians(35)), lat] * 111.0          # km, plane approximation

A = pd.read_parquet(f'{WORK}/crashes.parquet'); A = A[A.y.between(2019, 2025)]
holidays = set(A.loc[A.hol == '1', 'date'].unique())                              # public holidays as coded in the crash records
four_wheel = lambda k: k.isin(['01', '02', '03', '04', '05', '07', '11', '12', '13', '14', '17'])   # party type codes: passenger cars, trucks, buses, special vehicles
motorcycle = lambda k: k.isin(['31', '32', '33', '34', '35', '36', '43'])        # motorcycles and mopeds (43: specified small motorized bicycles, from 2023)
bicycle = lambda k: k.isin(['51', '52'])
OUTCOMES = {'all': lambda a: a.h == a.h, 'fatal': lambda a: a.fatal == 1, 'pedestrian': lambda a: a.typ == '01',
            'bicycle': lambda a: bicycle(a.kindA) | bicycle(a.kindB), 'motorcycle': lambda a: motorcycle(a.kindA) | motorcycle(a.kindB),
            'four_wheel_collision': lambda a: four_wheel(a.kindA) & four_wheel(a.kindB), 'primary_65plus': lambda a: a.ageA >= 65,
            'h00_05': lambda a: a.h < 6, 'h06_09': lambda a: a.h.between(6, 9), 'h10_15': lambda a: a.h.between(10, 15), 'h16_19': lambda a: a.h.between(16, 19), 'h20_23': lambda a: a.h >= 20}


def weather(files, months=None):
    w = pd.concat([pd.read_parquet(f'{WORK}/{f}') for f in files], ignore_index=True)
    if months: w = w[w.month.isin(months)]
    w['station_id'] = w.kind + w.block; w['date'] = pd.to_datetime(dict(year=w.year, month=w.month, day=w.day), errors='coerce')
    w = w.dropna(subset=['date']).drop_duplicates(['station_id', 'date']).sort_values(['station_id', 'date']).reset_index(drop=True)
    g = w.groupby('station_id'); prev = (w.date - g.date.shift(1)).dt.days.eq(1)
    for v in ('tmax', 'tmean', 'tmin'):
        if v in w: w[v + '_prev'] = g[v].shift(1).where(prev)
    return w


def panel(period, w, months):
    """Eligible station-years, assignment of crashes and counts by station and day for the months of one period."""
    o = w[w.month.isin(months)]
    ok = o.groupby(['station_id', 'year']).apply(lambda q: (q.tmin.notna() & q.tmax.notna()).mean(), include_groups=False).rename('c').reset_index(); ok = ok[ok.c >= 0.9]
    a = A[A.m.isin(months)]; out = []
    for y, g in a.groupby('y'):
        gs = st[st.station_id.isin(ok[ok.year == y].station_id)].reset_index(drop=True)
        _, i = cKDTree(xy(gs.lat.values, gs.lon.values)).query(xy(g.lat.values, g.lon.values)); out.append(g.assign(station_id=gs.station_id.values[i]))
    a = pd.concat(out)
    P = o.merge(ok[['station_id', 'year']], on=['station_id', 'year'])
    for k, f in OUTCOMES.items():
        P = P.merge(a[f(a)].groupby(['station_id', 'date']).size().rename(k), left_on=['station_id', 'date'], right_index=True, how='left')
    P[list(OUTCOMES)] = P[list(OUTCOMES)].fillna(0).astype(int)
    P['public_holiday'] = P.date.isin(holidays).astype(int); P['period'] = period
    print(period, 'station-days', len(P), 'stations', P.station_id.nunique(), 'crashes assigned', len(a), 'of', len(A[A.m.isin(months)]), flush=True)
    return P


parts = [panel('apr_sep', weather(['weather_daily_apr_sep.parquet']), [4, 5, 6, 7, 8, 9])]
w = weather(['weather_daily_apr_sep.parquet', 'weather_daily_oct.parquet'], months=[9, 10]); parts.append(panel('oct', w, [10]))
w = weather(['weather_daily_oct_mar.parquet'])
for name, m in [('nov', 11), ('dec', 12), ('jan', 1), ('feb', 2), ('mar', 3)]: parts.append(panel(name, w, [m]))
P = pd.concat(parts, ignore_index=True)

# traffic volume by station and day (May-September): sum of the daily counts of the valid detectors and their number
V = pd.read_parquet(f'{WORK}/station_day_volume.parquet').rename(columns={'sid': 'station_id', 'vol': 'traffic_volume', 'ndet': 'n_detectors'})
P = P.merge(V[['station_id', 'date', 'traffic_volume', 'n_detectors']], on=['station_id', 'date'], how='left')
P.loc[P.period != 'apr_sep', ['traffic_volume', 'n_detectors']] = np.nan
P = P.merge(st[['station_id', 'prec']].rename(columns={'prec': 'forecast_region'}), on='station_id')
P['station_type'] = np.where(P.station_id.str.startswith('s'), 'observatory', 'amedas')
P = P.rename(columns={'pr': 'precip', 'sun': 'sunshine', 'snowdepth': 'snow_depth'})
cols = ['period', 'station_id', 'station_type', 'forecast_region', 'date', 'tmax', 'tmean', 'tmin', 'tmax_prev', 'tmean_prev', 'tmin_prev', 'precip', 'sunshine', 'snowfall', 'snow_depth',
        'public_holiday'] + list(OUTCOMES) + ['traffic_volume', 'n_detectors']
P = P.sort_values(['period', 'station_id', 'date'])[cols]
P['date'] = P.date.dt.strftime('%Y-%m-%d')
for c in ('traffic_volume', 'n_detectors'): P[c] = P[c].astype('Int64')
os.makedirs(DATA, exist_ok=True); P.to_csv(f'{DATA}/station_day.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})
s = st[st.station_id.isin(P.station_id.unique())].assign(station_type=lambda d: np.where(d.kind == 's', 'observatory', 'amedas'))
s = s.rename(columns={'prec': 'forecast_region', 'name': 'name_ja', 'lat': 'latitude', 'lon': 'longitude', 'h': 'elevation_m'})
s[['station_id', 'station_type', 'forecast_region', 'name_ja', 'latitude', 'longitude', 'elevation_m']].round({'latitude': 5, 'longitude': 5}).sort_values('station_id').to_csv(f'{DATA}/stations.csv', index=False)
print('rows', len(P), 'stations', len(s))
