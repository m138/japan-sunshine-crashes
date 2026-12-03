"""Parse the JMA daily pages in work/jma_daily/ into three tables in work/:
  weather_daily_apr_sep.parquet   April-September: tmin, tmax, tmean, precipitation, humidity, sunshine duration
  weather_daily_oct.parquet       October: the same variables
  weather_daily_oct_mar.parquet   October-March: tmin, tmax, precipitation, sunshine duration, snowfall, deepest snow depth

Values that the JMA marks as missing or as based on incomplete data (']' or 'x') are set to missing; '--' (no phenomenon) is 0.
"""
import glob, os, re, warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work')
SUMMER = dict(tmin=('気温', '最低'), tmax=('気温', '最高'), tmean=('気温', '平均'), pr=('降水量', '合計'), rh=('湿度', '平均'), rhmin=('湿度', '最小'), sun=('日照',))
WINTER = dict(tmin=('気温', '最低'), tmax=('気温', '最高'), pr=('降水量', '合計'), sun=('日照',), snowfall=('降雪',), snowdepth=('最深積雪',))


def num(raw):
    raw = str(raw)
    if ']' in raw or '×' in raw: return np.nan
    v = re.sub(r'[\)\]\s#]', '', raw)
    if v == '--': return 0.0
    try: return float(v)
    except ValueError: return np.nan


def one(args):
    f, variables = args; kb, y, m = os.path.basename(f)[:-5].split('_')
    try: t = pd.read_html(f)[0]
    except Exception: return []
    cols = [' '.join(map(str, c)) for c in t.columns]
    def ix(words):
        r = [i for i, c in enumerate(cols) if all(w in c for w in words)]; return r[0] if r else None
    ii = [ix(w) for w in variables.values()]; out = []
    for _, r in t.iterrows():
        try: day = int(str(r.iloc[0]).strip())
        except ValueError: continue
        out.append([kb[0], kb[1:], int(y), int(m), day] + [num(r.iloc[i]) if i is not None else np.nan for i in ii])
    return out


def table(months, variables, name):
    fs = [f for f in glob.glob(os.path.join(WORK, 'jma_daily', '*.html')) if int(os.path.basename(f)[:-5].split('_')[2]) in months]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, [(f, variables) for f in fs], chunksize=50))
    D = pd.DataFrame([x for r in R for x in r], columns=['kind', 'block', 'year', 'month', 'day'] + list(variables))
    D.to_parquet(os.path.join(WORK, name)); print(name, D.shape, flush=True)


if __name__ == '__main__':
    table([4, 5, 6, 7, 8, 9], SUMMER, 'weather_daily_apr_sep.parquet')
    table([10], SUMMER, 'weather_daily_oct.parquet')
    table([10, 11, 12, 1, 2, 3], WINTER, 'weather_daily_oct_mar.parquet')
