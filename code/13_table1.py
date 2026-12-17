"""Descriptive statistics of the main analysis (Table 1).

Panel A: station-days, injury crashes and weather by category of sunshine duration (May-September 2019-2025).
Panel B: characteristics of the injury crashes analyzed. Output: results/table1_by_sunshine.csv, results/table1_crashes.csv.
"""
import os
import pandas as pd
from common import RESULTS, main_sample, SUN_CUTS, SUN_LABELS

A, K = main_sample(); M = A[A.month >= 5].copy()
M['sun_cat'] = pd.cut(M.sunshine, SUN_CUTS, right=False, labels=SUN_LABELS)
def row(g, label):
    return dict(sunshine=label, station_days=len(g), stations=g.station_id.nunique(), injury_crashes=int(g['all'].sum()),
                crashes_per_station_day=g['all'].mean(), sunshine_mean=g.sunshine.mean(),
                tmax_mean=g.tmax.mean(), tmax_sd=g.tmax.std(), tmean_mean=g.tmean.mean(), tmin_mean=g.tmin.mean(),
                precip_any_pct=100 * (g.precip > 0).mean(), precip_10_pct=100 * (g.precip >= 10).mean(),
                tmax30_pct=100 * (g.tmax >= 30).mean(), weekend_holiday_pct=100 * ((g.dow >= 5) | (g.public_holiday == 1)).mean())
T = pd.DataFrame([row(g, k) for k, g in M.groupby('sun_cat', observed=True)] + [row(M, 'All')])
T['station_days_pct'] = 100 * T.station_days / len(M); T['crashes_pct'] = 100 * T.injury_crashes / M['all'].sum()
T.to_csv(os.path.join(RESULTS, 'table1_by_sunshine.csv'), index=False); print(T.round(2).to_string())
N = M['all'].sum()
B = [(k, int(M[k].sum())) for k in ['bicycle', 'motorcycle', 'four_wheel_collision', 'pedestrian', 'primary_65plus', 'fatal', 'h06_09', 'h10_15', 'h16_19', 'night']]
B = pd.DataFrame(B, columns=['outcome', 'injury_crashes']); B['pct'] = 100 * B.injury_crashes / N
obs = M.station_type == 'observatory'
B = pd.concat([B, pd.DataFrame([dict(outcome='all', injury_crashes=int(N), pct=100.0),
               dict(outcome='crashes_at_observatories', injury_crashes=int(M.loc[obs, 'all'].sum()), pct=100 * M.loc[obs, 'all'].sum() / N)])])
B.to_csv(os.path.join(RESULTS, 'table1_crashes.csv'), index=False); print(B.round(1).to_string())
