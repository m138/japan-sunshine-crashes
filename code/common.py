"""Shared functions: conditional Poisson regression, spline basis, calendar variables and covariates.

The time-stratified case-crossover design is fitted as a conditional Poisson regression: within each stratum the daily
(or hourly) counts are multinomial given the stratum total, so the stratum intercepts drop out of the likelihood.
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
RESULTS = os.path.join(ROOT, 'results')
os.makedirs(RESULTS, exist_ok=True)


def cpois(y, X, strata, cluster, offset=None, max_iter=30):
    """Conditional Poisson regression with cluster-robust standard errors.

    y: counts; X: covariates (n x p); strata: stratum label of each row; cluster: cluster label of each row (forecast region);
    offset: optional log offset. Strata without events carry no information and are dropped.
    Returns (coefficients, standard errors, covariance matrix, number of rows used).
    """
    y = np.asarray(y, float); X = np.asarray(X, float); cluster = np.asarray(cluster)
    off = np.zeros(len(y)) if offset is None else np.asarray(offset, float)
    s = pd.factorize(np.asarray(strata))[0]; n = np.bincount(s, weights=y); keep = n[s] > 0
    y, X, s, cluster, off = y[keep], X[keep], pd.factorize(s[keep])[0], cluster[keep], off[keep]; n = np.bincount(s, weights=y)
    b = np.zeros(X.shape[1])
    for _ in range(max_iter):                                   # Newton-Raphson
        eta = X @ b + off; eta -= eta.max(); w = np.exp(eta); S = np.bincount(s, weights=w); mu = n[s] * w / S[s]
        g = X.T @ (y - mu)
        Mx = np.vstack([np.bincount(s, weights=mu * X[:, j]) for j in range(X.shape[1])]).T
        H = (X * mu[:, None]).T @ X - (Mx / n[:, None]).T @ Mx
        step = np.linalg.solve(H, g); b += step
        if np.abs(step).max() < 1e-8: break
    # robust variance: score of the conditional likelihood for each row, summed within clusters
    xbar = Mx / n[:, None]; u = (X - xbar[s]) * (y - mu)[:, None]
    cid = pd.factorize(cluster)[0]; U = np.vstack([np.bincount(cid, weights=u[:, j]) for j in range(X.shape[1])]).T
    Hi = np.linalg.inv(H); V = Hi @ (U.T @ U) @ Hi; G = U.shape[0]; V *= G / (G - 1)
    with np.errstate(invalid='ignore'):                          # a nuisance covariate with almost no variation can give a non-positive variance (reported as NaN)
        se = np.sqrt(np.diag(V))
    return b, se, V, int(keep.sum())


def rcs(x, knots):
    """Restricted cubic spline basis (linear term plus len(knots) - 2 nonlinear terms)."""
    x = np.asarray(x, float); k = np.asarray(knots, float); n = len(k); sc = (k[-1] - k[0]) ** 2; c = [x]; p = lambda z: np.clip(z, 0, None) ** 3
    for j in range(n - 2):
        c.append((p(x - k[j]) - p(x - k[n - 2]) * (k[n - 1] - k[j]) / (k[n - 1] - k[n - 2]) + p(x - k[n - 1]) * (k[n - 2] - k[j]) / (k[n - 1] - k[n - 2])) / sc)
    return np.column_stack(c)


KNOT_PCT = [5, 27.5, 50, 72.5, 95]
SUN_CUTS = [0, 1, 3, 5, 7, 9, 11, 99]; SUN_LABELS = ['0-1h', '1-3h', '3-5h', '5-7h', '7-9h', '9-11h', '11h+']      # main analysis
SUN_CUTS_OCT = [0, 1, 3, 5, 7, 9, 99]; SUN_LABELS_OCT = ['0-1h', '1-3h', '3-5h', '5-7h', '7-9h', '9h+']             # October (shorter days)


def sun_categories(sun, cuts=SUN_CUTS, labels=SUN_LABELS):
    """Indicator columns for the categories of sunshine duration (reference: less than 1 h)."""
    c = pd.cut(sun, cuts, right=False, labels=labels); return np.column_stack([(c == l).astype(float) for l in labels[1:]])


def load_station_day(period):
    """Read the station-day dataset for one period ('apr_sep', 'oct', 'nov', 'dec', 'jan', 'feb' or 'mar')."""
    P = pd.read_csv(os.path.join(DATA, 'station_day.csv.gz'), dtype={'station_id': str, 'forecast_region': str}, parse_dates=['date'])
    P = P[P.period == period].sort_values(['station_id', 'date']).reset_index(drop=True)
    P['year'] = P.date.dt.year; P['month'] = P.date.dt.month; P['dow'] = P.date.dt.dayofweek
    md = P.month * 100 + P.date.dt.day
    P['obon'] = md.between(813, 816).astype(float)                           # Obon holiday period, 13-16 August
    P['golden_week'] = ((md == 429) | md.between(503, 505)).astype(float)    # 29 April and 3-5 May
    P['night'] = P.h20_23 + P.h00_05                                         # 20:00-05:59
    P['stratum'] = P.station_id + '_' + P.year.astype(str) + '_' + P.date.dt.isocalendar().week.astype(str)   # station x year x ISO week
    return P


def base_covariates(P, day_of_week=True):
    """Precipitation in four categories (reference 0 mm), public holidays, Obon, Golden Week and day of the week."""
    C = [(P.precip > 0) & (P.precip < 10), (P.precip >= 10) & (P.precip < 30), P.precip >= 30, P.public_holiday == 1, P.obon == 1, P.golden_week == 1]
    if day_of_week: C += [P.dow == k for k in range(6)]
    return np.column_stack([np.asarray(c, float) for c in C])


def temperature_terms(P, knots, var='tmax'):
    """Spline terms of the temperature metric on the same day and on the previous day."""
    return np.hstack([rcs(P[var].values, knots), rcs(P[var + '_prev'].values, knots)])


def drop_constant(X, n_keep):
    """Remove covariate columns without variation (for example Obon outside August); the first n_keep columns are always kept."""
    keep = X.std(0) > 0; keep[:n_keep] = True; return X[:, keep]


def rr(b, se, i):
    return float(np.exp(b[i])), float(np.exp(b[i] - 1.96 * se[i])), float(np.exp(b[i] + 1.96 * se[i]))


OUTCOME_LABELS = {'all': 'All injury crashes', 'fatal': 'Fatal crashes', 'pedestrian': 'Pedestrian crashes', 'bicycle': 'Crashes involving bicycles',
                  'motorcycle': 'Crashes involving motorcycles', 'four_wheel_collision': 'Collisions between four-wheeled vehicles',
                  'primary_65plus': 'Primary party aged 65 years or older', 'h06_09': '06:00-09:59', 'h10_15': '10:00-15:59', 'h16_19': '16:00-19:59',
                  'night': 'Nighttime (20:00-05:59)'}
COMPLETE = ['tmax', 'tmax_prev', 'precip', 'sunshine']


def main_sample():
    """Station-days of April-September at the stations of the main analysis (stations with one or more assigned crashes in May-September),
    with complete temperature (same day and previous day), precipitation and sunshine duration. The main analysis uses the rows of May-September.
    Returns (table, knots of daily maximum temperature)."""
    P = load_station_day('apr_sep')
    n = P[P.month >= 5].groupby('station_id')['all'].sum()
    P = P[P.station_id.isin(n[n > 0].index)].dropna(subset=COMPLETE).reset_index(drop=True)
    return P, np.percentile(P.tmax, KNOT_PCT)


def fit_sunshine(Q, outcome, knots, form='categories', temperature=True, offset=None, day_of_week=True, strata='stratum',
                 cuts=SUN_CUTS, labels=SUN_LABELS, extra=None):
    """Conditional Poisson model of the daily number of crashes on sunshine duration.

    form='categories': indicators of the categories of sunshine duration (reference: less than 1 h).
    form='per_hour': linear term of sunshine duration (h) and an indicator of days with 0 h of sunshine; the first coefficient is the slope.
    Returns a list of dictionaries (one per category, or one for the slope)."""
    Q = Q.reset_index(drop=True)
    S = sun_categories(Q.sunshine, cuts, labels) if form == 'categories' else np.column_stack([Q.sunshine.values, (Q.sunshine == 0).astype(float)])
    C = [base_covariates(Q, day_of_week)]
    if temperature: C.append(temperature_terms(Q, knots))
    if extra is not None: C.append(np.asarray(extra, float))
    X = drop_constant(np.hstack([S] + C), S.shape[1])
    b, se, V, n = cpois(Q[outcome].values, X, Q[strata].values, Q.forecast_region.values, None if offset is None else np.log(Q[offset].values))
    with_crashes = Q.groupby('station_id')['all'].transform('sum') > 0          # stations with one or more crashes in the sample
    info = dict(outcome=outcome, events=int(Q[outcome].sum()), stations=Q.station_id[with_crashes].nunique(), station_days=int(with_crashes.sum()))
    names = labels[1:] if form == 'categories' else ['per 1 h']
    return [dict(info, sunshine=l, rr=rr(b, se, i)[0], lo=rr(b, se, i)[1], hi=rr(b, se, i)[2]) for i, l in enumerate(names)]


def month_sample(period, month=None, years=None):
    """Complete station-days of one calendar month at all eligible stations. Returns (table, knots of daily maximum temperature).
    Stations without crashes do not contribute to the likelihood; they enter only the percentiles used for the knots."""
    P = load_station_day(period)
    if month is not None: P = P[P.month == month]
    if years is not None: P = P[P.year.between(*years)]
    total = int(P['all'].sum())
    P = P.dropna(subset=COMPLETE).reset_index(drop=True); P.attrs['crashes_assigned'] = total
    return P, np.percentile(P.tmax, KNOT_PCT)
