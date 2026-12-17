"""Additional checks of the daily analysis (Supplementary Table 1b).

The rate ratio of all injury crashes per 1 h of sunshine (linear term of sunshine duration and an indicator of days with 0 h, as in Fig. 2)
is estimated in May-September with the strata and covariates of the main model
  1  with sunshine duration on the previous day and on the following day added (the following day is a negative control exposure:
     it cannot affect the crashes of the day, so an association would point to confounding that is shared by neighboring days),
  2  for each year, and without 2020-2021,
  3  separately for working days and for Saturdays, Sundays and public holidays (two slopes in one model).
Output: results/daily_additional_checks.csv
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS, main_sample, load_station_day, base_covariates, temperature_terms, drop_constant, cpois, fit_sunshine

A, K = main_sample(); M = A[A.month >= 5].reset_index(drop=True)          # main analysis: May-September
rows = []


def sun_terms(Q, var, mask=None):
    """Linear term of sunshine duration (h) and indicator of 0 h; with `mask`, only for the days of the mask."""
    m = np.ones(len(Q)) if mask is None else np.asarray(mask, float)
    return np.column_stack([Q[var].values * m, (Q[var] == 0).astype(float).values * m])


def fit(Q, terms):
    """Main model with the given sunshine terms (list of two-column arrays). Returns (coefficients, covariance); the slope of term i is coefficient 2 * i."""
    X = drop_constant(np.hstack(terms + [base_covariates(Q), temperature_terms(Q, K)]), 2 * len(terms))
    b, se, V, n = cpois(Q['all'].values, X, Q.stratum.values, Q.forecast_region.values)
    return b, V


def add(check, model, term, Q, e, s):
    rows.append(dict(check=check, model=model, term=term, events=int(Q['all'].sum()), stations=Q.station_id[Q.groupby('station_id')['all'].transform('sum') > 0].nunique(),
                     station_days=len(Q), rr=np.exp(e), lo=np.exp(e - 1.96 * s), hi=np.exp(e + 1.96 * s)))
    print(check, '|', model, '|', term, '|', len(Q), round(rows[-1]['rr'], 4), round(rows[-1]['lo'], 4), round(rows[-1]['hi'], 4), flush=True)


# 1 sunshine duration on the previous day and on the following day (station-days of the main analysis for which both are available)
P = pd.concat([load_station_day(p)[['station_id', 'date', 'sunshine']] for p in ('apr_sep', 'oct')], ignore_index=True)
S = M.merge(P.assign(date=P.date + pd.Timedelta(days=1)).rename(columns={'sunshine': 'sunshine_prev'}), on=['station_id', 'date'], how='left')
S = S.merge(P.assign(date=P.date - pd.Timedelta(days=1)).rename(columns={'sunshine': 'sunshine_next'}), on=['station_id', 'date'], how='left')
S = S.dropna(subset=['sunshine_prev', 'sunshine_next']).reset_index(drop=True)
print('station-days', len(M), '-> with sunshine duration on the previous and the following day', len(S))
print('correlation of sunshine duration within strata: same and previous day, same and following day',
      [round(float(np.corrcoef(S.sunshine - S.groupby('stratum').sunshine.transform('mean'), S[v] - S.groupby('stratum')[v].transform('mean'))[0, 1]), 3) for v in ('sunshine_prev', 'sunshine_next')])
LAG = {'sunshine': 'Same day', 'sunshine_prev': 'Previous day', 'sunshine_next': 'Following day'}
for model, vs in [('Same day', ['sunshine']), ('Same day and previous day', ['sunshine', 'sunshine_prev']), ('Same day and following day', ['sunshine', 'sunshine_next']),
                  ('Previous day, same day and following day', ['sunshine', 'sunshine_prev', 'sunshine_next'])]:
    b, V = fit(S, [sun_terms(S, v) for v in vs])
    for i, v in enumerate(vs): add('Adjacent days', model, LAG[v], S, b[2 * i], np.sqrt(V[2 * i, 2 * i]))

# 2 by year
for label, Q in [(str(y), M[M.year == y]) for y in range(2019, 2026)] + [('Without 2020-2021', M[~M.year.isin([2020, 2021])])]:
    r = fit_sunshine(Q, 'all', K, form='per_hour')[0]
    rows.append(dict(check='Year', model=label, term='Same day', events=r['events'], stations=r['stations'], station_days=r['station_days'], rr=r['rr'], lo=r['lo'], hi=r['hi']))
    print('Year |', label, '|', r['station_days'], round(r['rr'], 4), round(r['lo'], 4), round(r['hi'], 4), flush=True)

# 3 working days and non-working days (Saturdays, Sundays and public holidays)
off = ((M.dow >= 5) | (M.public_holiday == 1)).values
b, V = fit(M, [sun_terms(M, 'sunshine', ~off), sun_terms(M, 'sunshine', off)])
add('Type of day', 'Two slopes in one model', 'Working days', M[~off], b[0], np.sqrt(V[0, 0]))
add('Type of day', 'Two slopes in one model', 'Saturdays, Sundays and public holidays', M[off], b[2], np.sqrt(V[2, 2]))
add('Type of day', 'Two slopes in one model', 'Ratio of the two rate ratios (non-working days / working days)', M, b[2] - b[0], np.sqrt(V[0, 0] + V[2, 2] - 2 * V[0, 2]))
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'daily_additional_checks.csv'), index=False)
