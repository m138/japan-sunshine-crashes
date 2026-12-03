"""Download and parse the JMA tables of hourly values for the 40 meteorological observatories of the hourly analysis (July-August 2019-2025).

The 40 observatories (hourly_stations.csv) are the observatories with the largest numbers of assigned injury crashes at 10:00-15:59 in July-August.
Pages are saved to work/jma_hourly/ (one page per station and day, 17,360 pages) and parsed to work/weather_hourly.parquet with the columns
sid (station), date, h (the time shown in the table, 1-24), temp (temperature on the hour), prh and sun (precipitation and sunshine duration in the 1 h before the time shown).
"""
import datetime as dt, glob, os, re, subprocess, time, warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, '..', '..', 'work'); OUT = os.path.join(WORK, 'jma_hourly'); os.makedirs(OUT, exist_ok=True)


def get(job):
    prec, kind, block, x = job; fn = os.path.join(OUT, f'{kind}{block}_{x:%Y%m%d}.html')
    if os.path.exists(fn) and os.path.getsize(fn) > 5000: return
    url = f'https://www.data.jma.go.jp/stats/etrn/view/hourly_{kind}1.php?prec_no={prec}&block_no={block}&year={x.year}&month={x.month}&day={x.day}&view='
    for _ in range(3):
        subprocess.run(['curl', '-s', '-m', '40', url, '-o', fn])
        if os.path.exists(fn) and os.path.getsize(fn) > 5000: break
        time.sleep(2)


def num(raw):
    raw = str(raw)
    if ']' in raw or '×' in raw or raw in ('nan', '///'): return np.nan
    v = re.sub(r'[\)\]\s#]', '', raw)
    if v == '--': return 0.0
    try: return float(v)
    except ValueError: return np.nan


def one(f):
    sid, d = os.path.basename(f)[:-5].split('_')
    try: t = pd.read_html(f)[0]
    except Exception: return []
    cols = [' '.join(map(str, c)) for c in t.columns]
    it = [i for i, c in enumerate(cols) if '気温' in c][0]; ip = [i for i, c in enumerate(cols) if '降水量' in c][0]; isn = [i for i, c in enumerate(cols) if '日照' in c]; out = []
    for _, r in t.iterrows():
        try: h = int(str(r.iloc[0]).strip())
        except ValueError: continue
        out.append((sid, d, h, num(r.iloc[it]), num(r.iloc[ip]), num(r.iloc[isn[0]]) if isn else np.nan))
    return out


if __name__ == '__main__':
    st = pd.read_csv(os.path.join(HERE, 'hourly_stations.csv'), dtype=str)
    days = [dt.date(y, m, 1) + dt.timedelta(k) for y in range(2019, 2026) for m in (7, 8) for k in range(31)]
    with ThreadPoolExecutor(12) as ex: list(ex.map(get, [(r.prec, r.kind, r.block, x) for r in st.itertuples() for x in days]))
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, glob.glob(os.path.join(OUT, '*.html')), chunksize=100))
    H = pd.DataFrame([x for r in R for x in r], columns=['sid', 'd', 'h', 'temp', 'prh', 'sun'])
    H['date'] = pd.to_datetime(H.d, format='%Y%m%d'); H.drop(columns='d').to_parquet(os.path.join(WORK, 'weather_hourly.parquet')); print(H.shape)
