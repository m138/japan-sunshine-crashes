"""Parse the main records (honhyo) of the Traffic Accident Statistics open data of the National Police Agency into work/crashes.parquet.

Source: https://www.npa.go.jp/publications/statistics/koutsuu/opendata/index_opendata.html
Save the main record files of 2019-2025 as work/npa/honhyo_2019.csv ... honhyo_2025.csv (Shift_JIS, as published).
One row per injury crash. Crashes are kept when the date is valid and the coordinates are inside Japan (20-46 N, 122-154 E).
Columns: y, m, d, h (date and hour of occurrence), lat, lon (degrees), typ (crash type; '01' is person versus vehicle), fatal (1 if one or more deaths),
kindA, kindB (type of the primary and the secondary party), ageA, ageB, hol (public holiday flag), and other fields that are not used in the analysis.
"""
import os
import pandas as pd
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work')


def degrees(s, nd):
    """Coordinates are given as degrees, minutes, seconds and milliseconds in one number (ddmmssmmm or dddmmssmmm)."""
    s = s.str.strip().str.zfill(nd + 7)
    return pd.to_numeric(s.str[:nd], errors='coerce') + pd.to_numeric(s.str[nd:nd + 2], errors='coerce') / 60 + pd.to_numeric(s.str[nd + 2:], errors='coerce') / 1000 / 3600


out = []
for y in range(2019, 2026):
    d = pd.read_csv(os.path.join(WORK, 'npa', f'honhyo_{y}.csv'), encoding='cp932', dtype=str)
    d.columns = [c.replace('　', '').replace(' ', '') for c in d.columns]
    out.append(pd.DataFrame({
        'y': pd.to_numeric(d['発生日時年']), 'm': pd.to_numeric(d['発生日時月']), 'd': pd.to_numeric(d['発生日時日']), 'h': pd.to_numeric(d['発生日時時'], errors='coerce'),
        'pref': d['都道府県コード'], 'lat': degrees(d['地点緯度（北緯）'], 2), 'lon': degrees(d['地点経度（東経）'], 3), 'typ': d['事故類型'],
        'fatal': (d['事故内容'] == '1').astype('int8'), 'ageA': pd.to_numeric(d['年齢（当事者A）'], errors='coerce'), 'kindA': d['当事者種別（当事者A）'],
        'kindB': d['当事者種別（当事者B）'], 'ageB': pd.to_numeric(d['年齢（当事者B）'], errors='coerce'), 'cas': pd.to_numeric(d['死者数']) + pd.to_numeric(d['負傷者数']),
        'surf': d['路面状態'], 'daynight': d['昼夜'], 'weather': d['天候'], 'road': pd.to_numeric(d['路線コード'].str[:4], errors='coerce'),
        'dow': d['曜日(発生年月日)'], 'hol': d['祝日(発生年月日)']}))
    print(y, len(d), flush=True)
a = pd.concat(out, ignore_index=True)
a['date'] = pd.to_datetime(dict(year=a.y, month=a.m, day=a.d), errors='coerce')
a = a[a.lat.between(20, 46) & a.lon.between(122, 154) & a.date.notna()]
a.to_parquet(os.path.join(WORK, 'crashes.parquet')); print('crashes', len(a))
