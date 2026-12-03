"""Download the JMA tables of daily values (one HTML page per station, year and month) to work/jma_daily/.

Source: past weather data search of the Japan Meteorological Agency, https://www.data.jma.go.jp/stats/etrn/index.php
Stations: stations in jma_stations.csv that observe temperature, are in operation and are at an elevation of 300 m or lower.
About 64,600 pages for 2019-2025; a page that is already saved is skipped, so the script can be run again after an interruption.
usage: python3 01_fetch_weather_daily.py [month ...]     (default: all 12 months)
"""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'work', 'jma_daily'); os.makedirs(OUT, exist_ok=True)
d = pd.read_csv(os.path.join(HERE, 'jma_stations.csv'), dtype=str)
d = d[(d.f_tem != '0') & (d.end_y == '9999') & (d.h.astype(float) <= 300)]
months = [int(m) for m in sys.argv[1:]] or list(range(1, 13))
jobs = [(r.prec, r.kind, r.block, y, m) for r in d.itertuples() for y in range(2019, 2026) for m in months]


def get(job):
    prec, kind, block, y, m = job; fn = os.path.join(OUT, f'{kind}{block}_{y}_{m}.html')       # kind: s = observatory, a = AMeDAS station
    if os.path.exists(fn) and os.path.getsize(fn) > 5000: return
    url = f'https://www.data.jma.go.jp/stats/etrn/view/daily_{kind}1.php?prec_no={prec}&block_no={block}&year={y}&month={m}&day=&view='
    for _ in range(3):
        subprocess.run(['curl', '-s', '-m', '40', url, '-o', fn])
        if os.path.exists(fn) and os.path.getsize(fn) > 5000: break
        time.sleep(2)


with ThreadPoolExecutor(12) as ex: list(ex.map(get, jobs))
print('pages', len(jobs))
