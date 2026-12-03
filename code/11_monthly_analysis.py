"""October validation and supplementary analysis by month (Results, second section; Fig. 2; Supplementary Fig. 1; Supplementary Table 3).

Each month is fitted separately with the model of the daily analysis. The knots of daily maximum temperature are set from the data of each month.
Output: results/october.csv, results/monthly_per_hour.csv.
"""
import os
import numpy as np
import pandas as pd
from common import RESULTS, month_sample, fit_sunshine, SUN_CUTS_OCT, SUN_LABELS_OCT

# ---- October: prespecified validation -------------------------------------------------------------------------------------------------
P, K = month_sample('oct')
n = P.groupby('station_id')['all'].sum()
print('October: stations with data', len(n), 'stations with one or more crashes', int((n > 0).sum()), 'station-days', len(P), 'injury crashes', int(P['all'].sum()), 'assigned before exclusions', P.attrs['crashes_assigned'])
rows = []
for o in ['all', 'four_wheel_collision', 'bicycle', 'motorcycle', 'night']:          # primary estimate: all injury crashes per 1 h of sunshine
    rows += [dict(analysis='October, per 1 h of sunshine', **r) for r in fit_sunshine(P, o, K, form='per_hour')]
    print('October per 1 h', o, [round(rows[-1][k], 4) for k in ('rr', 'lo', 'hi')], flush=True)
for o in ['all', 'four_wheel_collision']:
    rows += [dict(analysis='October, categories of sunshine duration', **r) for r in fit_sunshine(P, o, K, cuts=SUN_CUTS_OCT, labels=SUN_LABELS_OCT)]
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'october.csv'), index=False)

# ---- all 12 months, month by month -----------------------------------------------------------------------------------------------------
PERIOD = {4: 'apr_sep', 5: 'apr_sep', 6: 'apr_sep', 7: 'apr_sep', 8: 'apr_sep', 9: 'apr_sep', 10: 'oct', 11: 'nov', 12: 'dec', 1: 'jan', 2: 'feb', 3: 'mar'}
rows = []


def month_rows(m, label, years=None, snow=False):
    P, K = month_sample(PERIOD[m], m, years)
    extra = np.column_stack([P.snowfall.fillna(0) > 0, P.snow_depth.fillna(0) > 0]) if snow else None      # indicators of snowfall and of snow cover
    for o in ['all', 'night']:
        r = fit_sunshine(P, o, K, form='per_hour', extra=extra)[0]
        rows.append(dict(month=m, analysis=label, mean_sunshine_h=P.sunshine.mean(), **r)); print(m, label, o, round(r['rr'], 4), round(r['lo'], 4), round(r['hi'], 4), flush=True)


for m in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]:
    month_rows(m, 'Main specification')
for m in [11, 12, 1, 2, 3]:
    month_rows(m, 'With indicators of snowfall and snow cover', snow=True)
month_rows(12, 'December, 2019-2024 only', years=(2019, 2024))
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, 'monthly_per_hour.csv'), index=False)
