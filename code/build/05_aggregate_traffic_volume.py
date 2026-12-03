"""Aggregate the 5-min counts of the JARTIC traffic count open data ("cross-section traffic volume", detectors of the prefectural police).

Source: Japan Road Traffic Information Center (JARTIC), https://www.jartic.or.jp/service/opendata/
Historical monthly archives were obtained from a third-party archive hosted by Compusophia.com (guide: https://www.compusophia.com/en/notes/1;
files at http://storage.compusophia.com:1475/traffic/typeB/YYYY_MM.zip). One monthly archive is several GB, so each month was processed separately.

  python3 05_aggregate_traffic_volume.py daily  YYYY_MM <folder with YYYY_MM.zip>    -> work/jartic/daily_YYYY_MM.csv.gz
  python3 05_aggregate_traffic_volume.py hourly YYYY_MM <folder with YYYY_MM.zip>    -> work/jartic/hourly_YYYY_MM.csv.gz
  python3 05_aggregate_traffic_volume.py stations                                    -> work/station_day_volume.parquet

daily (May-September): for each detector and day, the number of valid 5-min values (n), the daily total (vol) and totals by time of day.
hourly (July-August): the same with totals by hour (h00-h23), for the second-order grid cells listed in grid_cells_hourly.txt.
stations: detector-days with 276 or more valid 5-min values, from detectors with such days on at least 95% of the days of the month, summed
by weather station and day; each second-order grid cell is assigned to the nearest weather station within 20 km of the center of the cell.
The archives hold zip or lzh files inside zip files; the `lha` command (package lhasa) is needed for lzh files.
"""
import glob, os, shutil, subprocess, sys, zipfile
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, '..', '..', 'work'); OUT = os.path.join(WORK, 'jartic'); os.makedirs(OUT, exist_ok=True)
mode = sys.argv[1]

if mode in ('daily', 'hourly'):
    ym, SRC = sys.argv[2], sys.argv[3]
    BANDS = [(h, h) for h in range(24)] if mode == 'hourly' else [(0, 5), (6, 9), (10, 15), (16, 19), (20, 23)]
    name = (lambda a, b: f'h{a:02d}') if mode == 'hourly' else (lambda a, b: f'v{a:02d}_{b:02d}')
    CELLS = set(l.strip() for l in open(os.path.join(HERE, 'grid_cells_hourly.txt')) if l.strip()) if mode == 'hourly' else None
    res = []

    def process_csv(fobj):
        parts = []
        for ch in pd.read_csv(fobj, encoding='cp932', dtype=str, chunksize=2_000_000, on_bad_lines='skip'):
            ch.columns = [c.strip() for c in ch.columns]
            t = pd.to_datetime(ch['時刻'], format='%Y/%m/%d %H:%M', errors='coerce'); v = pd.to_numeric(ch['断面交通量'], errors='coerce')
            d = pd.DataFrame({'date': t.dt.strftime('%Y-%m-%d'), 'h': t.dt.hour, 'src': ch['情報源コード'], 'pt': ch['計測地点番号'], 'mesh': ch['2次メッシュコード'], 'v': v.where(v >= 0)})
            d = d.dropna(subset=['date'])
            if CELLS is not None: d = d[d.mesh.astype(str).str.strip().str.zfill(6).isin(CELLS)]
            if d.empty: continue
            d['ok'] = d.v.notna().astype(int)
            for a, b in BANDS: d[name(a, b)] = d.v.where(d.h.between(a, b))
            parts.append(d.groupby(['date', 'src', 'pt', 'mesh']).agg(n=('ok', 'sum'), vol=('v', 'sum'), **{name(a, b): (name(a, b), 'sum') for a, b in BANDS}).reset_index())
        if parts: res.append(pd.concat(parts).groupby(['date', 'src', 'pt', 'mesh'], as_index=False).sum())

    def handle(path):
        """path: a csv file or an archive (zip or lzh) that holds csv files or further archives."""
        with open(path, 'rb') as f: magic = f.read(8)
        if path.lower().endswith('.csv'):
            with open(path, 'rb') as f: process_csv(f)
        elif magic[:2] == b'PK':
            z = zipfile.ZipFile(path)
            for m in z.infolist():
                if m.is_dir(): continue
                if m.filename.lower().endswith('.csv'):
                    with z.open(m) as f: process_csv(f)
                else:
                    tmp = os.path.join(SRC, 'inner'); os.makedirs(tmp, exist_ok=True); p = z.extract(m, tmp); handle(p); os.remove(p)
        elif magic[2:5] == b'-lh':
            tmp = os.path.join(SRC, f'lzh_{os.getpid()}'); os.makedirs(tmp, exist_ok=True); subprocess.run(['lha', 'xqw=' + tmp, path], check=False)
            for p in glob.glob(tmp + '/**/*', recursive=True):
                if os.path.isfile(p): handle(p)
            shutil.rmtree(tmp, ignore_errors=True)
        else: print('skipped (unknown format)', path)

    handle(os.path.join(SRC, f'{ym}.zip'))
    A = pd.concat(res).groupby(['date', 'src', 'pt', 'mesh'], as_index=False).sum()
    A.to_csv(os.path.join(OUT, f'{mode}_{ym}.csv.gz'), index=False, compression='gzip'); print(ym, 'detector-days', len(A), 'detectors', A[['src', 'pt']].drop_duplicates().shape[0])

else:
    from scipy.spatial import cKDTree
    T = []
    for f in sorted(glob.glob(os.path.join(OUT, 'daily_*.csv.gz'))):
        d = pd.read_csv(f, dtype={'src': str, 'pt': str, 'mesh': str}); d = d[d.n.between(276, 288)]
        T.append(d[d.groupby(['src', 'pt']).date.transform('nunique') >= 0.95 * d.date.nunique()])
    T = pd.concat(T); m = T.mesh.str.zfill(6)
    T['lat'] = m.str[:2].astype(int) / 1.5 + m.str[4].astype(int) * 5 / 60 + 2.5 / 60; T['lon'] = m.str[2:4].astype(int) + 100 + m.str[5].astype(int) * 7.5 / 60 + 3.75 / 60
    # weather stations that are eligible in one or more years (at least 90% of the daily maximum and minimum temperatures in May-September)
    w = pd.read_parquet(os.path.join(WORK, 'weather_daily_apr_sep.parquet')); w = w[w.month.between(5, 9)]; w['sid'] = w.kind + w.block
    ok = w.groupby(['sid', 'year']).apply(lambda q: (q.tmin.notna() & q.tmax.notna()).mean(), include_groups=False); ok = ok[ok >= 0.9].reset_index().sid.unique()
    st = pd.read_csv(os.path.join(HERE, 'jma_stations.csv'), dtype=str); st['sid'] = st.kind + st.block
    st = st.drop_duplicates('sid'); st = st[st.sid.isin(ok)].reset_index(drop=True); st[['lat', 'lon']] = st[['lat', 'lon']].astype(float)
    xy = lambda lat, lon: np.c_[lon * np.cos(np.radians(35)), lat] * 111.0
    cells = T[['mesh', 'lat', 'lon']].drop_duplicates('mesh'); dist, i = cKDTree(xy(st.lat.values, st.lon.values)).query(xy(cells.lat.values, cells.lon.values))
    cells['sid'] = st.sid.values[i]; T = T.merge(cells.loc[dist <= 20, ['mesh', 'sid']], on='mesh')
    cols = ['vol', 'v00_05', 'v06_09', 'v10_15', 'v16_19', 'v20_23']
    V = T.groupby(['sid', 'date'])[cols].sum().reset_index(); V['ndet'] = T.groupby(['sid', 'date']).size().values; V['date'] = pd.to_datetime(V.date)
    V.to_parquet(os.path.join(WORK, 'station_day_volume.parquet')); print('station-days with traffic volume', len(V), 'stations', V.sid.nunique())
