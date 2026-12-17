"""Figures 1-4 and Supplementary Fig. 1 (PNG and PDF).

Inputs: the files in results/ written by the analysis scripts (10, 11, 12, 20, 21 and 22).
Outputs: figures/Fig{1..4}.{png,pdf} and figures/SupplementaryFig1.{png,pdf}
Size: double column 180 mm (Figs. 1-3, Supplementary Fig. 1) or single column 88 mm (Fig. 4). Lines are 1 pt or wider. Text is 6.5-7.5 pt, panel letters are 8 pt bold lower case.
Font: Arial if it is installed, otherwise Liberation Sans (metric-compatible with Arial), otherwise Helvetica. Set G_FONT to choose another font.
PDF: vector, RGB, text stays as text (embedded TrueType, Type 42), so labels can be edited. PNG: 600 dpi.
"""
import os, numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, 'results') + '/'; O = os.path.join(ROOT, 'figures') + '/'; os.makedirs(O, exist_ok=True)
def pick_font():
    from matplotlib import font_manager
    for f in filter(None, [os.environ.get('G_FONT'), 'Arial', 'Liberation Sans', 'Helvetica']):
        try: font_manager.findfont(f, fallback_to_default=False); return f
        except ValueError: pass
    return 'DejaVu Sans'
FONT = pick_font(); print('font:', FONT)
LW = 1.0   # thinnest line in the figures (pt)
mpl.rcParams.update({'font.family': FONT, 'font.size': 7, 'axes.titlesize': 7.5, 'axes.labelsize': 7, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5,
    'legend.fontsize': 6.5, 'axes.edgecolor': '#c3c2b7', 'axes.linewidth': LW, 'xtick.color': '#52514e', 'ytick.color': '#52514e', 'xtick.labelcolor': '#000000', 'ytick.labelcolor': '#000000', 'axes.labelcolor': '#000000', 'text.color': '#000000',
    'xtick.major.width': LW, 'ytick.major.width': LW, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'axes.spines.top': False, 'axes.spines.right': False,
    'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.dpi': 600, 'pdf.fonttype': 42, 'ps.fonttype': 42, 'axes.unicode_minus': True, 'legend.frameon': False})
INK = '#000000'; INK2 = '#52514e'; GRID = '#e1e0d9'; BLUE = '#2a78d6'; ORANGE = '#eb6834'; GRAY = '#898781'; MM = 1 / 25.4
LEG = dict(frameon=True, facecolor='white', edgecolor='none', framealpha=1, borderpad=0.25)   # white box so that grid lines do not run through legend text
def panel(ax, s, x=-0.02, y=1.03): ax.text(x, y, s, transform=ax.transAxes, fontsize=8, fontweight='bold', va='bottom', ha='right', color=INK)
def head(f, ax, letter, title, x, dy=0.012):
    """Panel letter and left-aligned title in figure coordinates (for panels with long row labels)."""
    y = ax.get_position().y1 + dy
    f.text(x, y, letter, fontsize=8, fontweight='bold', va='bottom', ha='left', color=INK)
    f.text(x + 0.022, y, title, fontsize=7.5, va='bottom', ha='left', color=INK)
def ref(ax, horizontal=True):
    (ax.axhline if horizontal else ax.axvline)(1, color=INK2, lw=LW, ls=(0, (3, 2)), zorder=1)
def pt(ax, x, y, lo, hi, c=BLUE, horizontal=False, filled=True, ms=4.5):
    kw = dict(fmt='o', color=c, ms=ms, mfc=c if filled else 'white', mec=c, mew=1.0, elinewidth=1.0, capsize=0, zorder=3)
    if horizontal: ax.errorbar(y, x, xerr=[[y - lo], [hi - y]], **kw)
    else: ax.errorbar(x, y, yerr=[[y - lo], [hi - y]], **kw)
def save(f, n):
    f.savefig(O + n + '.png', metadata={'Software': None}); f.savefig(O + n + '.pdf', metadata={'Creator': None, 'Producer': None, 'CreationDate': None}); plt.close(f)
fmt = lambda r, l, h, d=2: f'{r:.{d}f} ({l:.{d}f}–{h:.{d}f})'
DC = pd.read_csv(D + 'daily_categories.csv'); DH = pd.read_csv(D + 'daily_per_hour.csv').set_index('outcome')
LAB = ['1-3h', '3-5h', '5-7h', '7-9h', '9-11h', '11h+']


def wide(T, analysis, outcome='all'):
    """One model as a row with RR_<category>, lo_<category>, hi_<category>."""
    t = T[(T.analysis == analysis) & (T.outcome == outcome)]; r = {}
    for x in t.itertuples(): r[f'RR_{x.sunshine}'] = x.rr; r[f'lo_{x.sunshine}'] = x.lo; r[f'hi_{x.sunshine}'] = x.hi
    return r


MAIN = wide(DC, 'Main model'); NOTEMP = wide(DC, 'Without adjustment for temperature'); XL = ['<1', '1–3', '3–5', '5–7', '7–9', '9–11', '≥11']
YRR = 'Rate ratio of injury crashes\n(reference: <1 h of sunshine)'

# ---------- Fig. 1 ----------
f = plt.figure(figsize=(180 * MM, 150 * MM)); g = f.add_gridspec(2, 2, height_ratios=[1, 1.05], hspace=0.42, wspace=0.42, left=0.085, right=0.985, top=0.935, bottom=0.075)
ax = f.add_subplot(g[0, 0]); ref(ax); AX_A = ax
for i, (row, c, fill, lb) in enumerate([(NOTEMP, GRAY, False, 'Not adjusted for temperature'), (MAIN, BLUE, True, 'Adjusted for daily maximum temperature\n(same day and previous day)')]):
    dx = -0.12 if i == 0 else 0.12
    ax.errorbar([0 + dx], [1], fmt='o', color=c, ms=4.5, mfc=c if fill else 'white', mec=c, mew=1.0, label=lb, zorder=3)
    for j, l in enumerate(LAB): pt(ax, j + 1 + dx, row[f'RR_{l}'], row[f'lo_{l}'], row[f'hi_{l}'], c, filled=fill)
r = MAIN; ax.annotate(f"{r['RR_11h+']:.2f}", (6.12, r['hi_11h+']), xytext=(0, 3), textcoords='offset points', ha='center', fontsize=6.5, color=INK)
ax.set_xticks(range(7)); ax.set_xticklabels(XL); ax.set_ylim(0.97, 1.32); ax.set_yticks(np.arange(1.0, 1.26, 0.05)); ax.set_xlabel('Sunshine duration (h per day)'); ax.set_ylabel(YRR)
ax.grid(axis='y', color=GRID, lw=LW); ax.set_axisbelow(True); ax.legend(loc='upper left', handletextpad=0.2, borderaxespad=0.2, **LEG)
head(f, ax, 'a', 'By category of sunshine duration\n(May–September, all injury crashes)', ax.get_position().x0 - 0.022)

ax = f.add_subplot(g[:, 1])
m = lambda o: wide(DC, 'Main model', o)
rows = [('All injury crashes', MAIN), None, ('Crashes involving motorcycles', m('motorcycle')), ('Crashes involving bicycles', m('bicycle')), ('Primary party aged ≥65 years', m('primary_65plus')),
        ('Pedestrian crashes', m('pedestrian')), ('Collisions between\nfour-wheeled vehicles', m('four_wheel_collision')), ('Fatal crashes', m('fatal')), None,
        ('06:00–09:59', m('h06_09')), ('10:00–15:59', m('h10_15')), ('16:00–19:59', m('h16_19')), ('Nighttime (20:00–05:59)', m('night'))]
ys = []; labs = []; y = 0
for it in rows:
    if it is None: y += 0.6; continue
    lb, r = it; night = lb.startswith('Nighttime'); c = GRAY if night else BLUE
    pt(ax, -y, r['RR_11h+'], r['lo_11h+'], r['hi_11h+'], c, horizontal=True, filled=not night)
    ax.text(1.60, -y, fmt(r['RR_11h+'], r['lo_11h+'], r['hi_11h+']), va='center', ha='left', fontsize=8, color=INK, clip_on=False)
    ys.append(-y); labs.append(lb); y += 1
ref(ax, False); ax.set_yticks(ys); ax.set_yticklabels(labs); ax.tick_params(axis='y', length=0); ax.set_xlim(0.95, 1.58); ax.set_ylim(-y + 0.4, 0.7)
ax.grid(axis='x', color=GRID, lw=LW); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
ax.set_xlabel('Rate ratio of injury crashes\n(≥11 h versus <1 h of sunshine)')
ax.text(1.60, 0.62, 'RR (95% CI)', fontsize=8, color=INK, ha='left', va='bottom', clip_on=False)
ax.set_position([0.655, 0.09, 0.19, AX_A.get_position().y1 - 0.09]); head(f, ax, 'b', 'By party type and time of day\n(May–September)', 0.485)   # same top as panel a

ax = f.add_subplot(g[1, 0]); ref(ax)
names = ['April', 'May', 'June', 'July', 'August', 'September']
for i, n in enumerate(names):
    r = wide(DC, n); pt(ax, i, r['RR_11h+'], r['lo_11h+'], r['hi_11h+'], BLUE)
for i, n in enumerate(['April-May, daily maximum temperature below 25 deg C', 'July-August, daily maximum temperature 30 deg C or higher']):
    r = wide(DC, n); pt(ax, 7 + i * 1.7, r['RR_11h+'], r['lo_11h+'], r['hi_11h+'], ORANGE)
    ax.annotate(f"{r['RR_11h+']:.2f}", (7 + i * 1.7, r['hi_11h+']), xytext=(0, 3), textcoords='offset points', ha='center', fontsize=6.5, color=INK)
ax.axvline(6, color=GRID, lw=LW)
ax.set_xticks(list(range(6)) + [7, 8.7]); ax.set_xticklabels(['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Apr–May\n<25 °C', 'Jul–Aug\n≥30 °C']); ax.set_ylim(0.97, 1.42); ax.set_xlim(-0.6, 9.5)
ax.set_ylabel('Rate ratio of injury crashes\n(≥11 h versus <1 h of sunshine)'); ax.grid(axis='y', color=GRID, lw=LW); ax.set_axisbelow(True)
head(f, ax, 'c', 'By month, and on days limited by\ndaily maximum temperature', ax.get_position().x0 - 0.022)
save(f, 'Fig1')

# ---------- Fig. 2 ----------
OC = pd.read_csv(D + 'october.csv'); o1 = OC[OC.analysis == 'October, per 1 h of sunshine'].set_index('outcome'); oc = wide(OC, 'October, categories of sunshine duration')
f, axs = plt.subplots(1, 2, figsize=(180 * MM, 78 * MM), gridspec_kw=dict(width_ratios=[1, 1.25], wspace=0.36, left=0.305, right=0.985, top=0.86, bottom=0.17))
ax = axs[0]; ref(ax, False)
R = [('May–September: all injury crashes', DH.loc['all'], BLUE, True), ('October: all injury crashes\n(primary estimate)', o1.loc['all'], ORANGE, True), None,
     ('October: crashes involving bicycles', o1.loc['bicycle'], ORANGE, True), ('October: crashes involving motorcycles', o1.loc['motorcycle'], ORANGE, True),
     ('October: collisions between\nfour-wheeled vehicles', o1.loc['four_wheel_collision'], ORANGE, True), ('October: nighttime (20:00–05:59)', o1.loc['night'], ORANGE, False)]
ys = []; labs = []; y = 0
for it in R:
    if it is None: y += 0.6; continue
    lb, r, c, fill = it; pt(ax, -y, r['rr'], r['lo'], r['hi'], c, horizontal=True, filled=fill)
    ax.text(r['hi'] + 0.0012, -y, f"{r['rr']:.3f}", va='center', ha='left', fontsize=6.5, color=INK); ys.append(-y); labs.append(lb); y += 1
ax.set_yticks(ys); ax.set_yticklabels(labs); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False); ax.set_xlim(0.992, 1.044); ax.set_ylim(-y + 0.4, 0.7)
ax.grid(axis='x', color=GRID, lw=LW); ax.set_axisbelow(True); ax.set_xlabel('Rate ratio of injury crashes\nper 1 h of sunshine'); head(f, ax, 'a', 'Per 1 h of sunshine', 0.012)
ax = axs[1]; ref(ax)
r = MAIN
ax.errorbar([-0.12], [1], fmt='o', color=BLUE, ms=4.5, label='May–September (main analysis)'); ax.errorbar([0.12], [1], fmt='o', color=ORANGE, ms=4.5, label='October (validation)')
for j, l in enumerate(LAB): pt(ax, j + 1 - 0.12, r[f'RR_{l}'], r[f'lo_{l}'], r[f'hi_{l}'], BLUE)
for j, l in enumerate(['1-3h', '3-5h', '5-7h', '7-9h', '9h+']): pt(ax, (j + 1 + 0.12 if l != '9h+' else 5.5), oc[f'RR_{l}'], oc[f'lo_{l}'], oc[f'hi_{l}'], ORANGE)
ax.annotate('October: ≥9 h', (5.5, oc['RR_9h+']), xytext=(-6, 0), textcoords='offset points', ha='right', va='center', fontsize=6.5, color=INK)
ax.set_xticks(range(7)); ax.set_xticklabels(XL); ax.set_ylim(0.97, 1.335); ax.set_yticks(np.arange(1.0, 1.26, 0.05)); ax.set_xlabel('Sunshine duration (h per day)'); ax.set_ylabel(YRR)
ax.grid(axis='y', color=GRID, lw=LW); ax.set_axisbelow(True); ax.legend(loc='upper left', handletextpad=0.2, borderaxespad=0.2, **LEG); head(f, ax, 'b', 'By category of sunshine duration (all injury crashes)', ax.get_position().x0 - 0.075)
save(f, 'Fig2')

# ---------- Fig. 3 ----------
HR = pd.read_csv(D + 'hourly.csv'); HB = pd.read_csv(D + 'hourly_bootstrap_intervals.csv')
from types import SimpleNamespace as NS
hr = lambda model, outcome, volume: HR[(HR.model == model) & (HR.outcome == outcome) & (HR.traffic_volume_offset == volume)].iloc[0]


def boot(model, outcome, volume, key):
    """Point estimate with the percentile interval of the cluster bootstrap (the largest number of replicates)."""
    p = hr('Fixed effects for station x day of week x hour', outcome, volume); b = HB[HB.model == key].sort_values('replicates').iloc[-1]
    return NS(point=p.rr, lo_pct=b.lo, hi_pct=b.hi)


a0 = hr('Fixed effects for hour', 'all', False); a1 = hr('Fixed effects for hour', 'all', True)
f0 = boot('', 'all', False, 'all_no_volume'); ba = boot('', 'all', True, 'all'); bc = boot('', 'four_wheel_collision', True, 'four_wheel_collision')
TCk = pd.read_csv(D + 'hourly_traffic_checks.csv').set_index('model').loc['volume_ratio']   # traffic volume itself, fixed effects of the main model (22_hourly_traffic_checks.py)
vol = NS(rr=TCk.estimate, lo_robust=TCk.lo_bootstrap, hi_robust=TCk.hi_bootstrap)
f, axs = plt.subplots(1, 2, figsize=(180 * MM, 72 * MM)); axs[0].set_position([0.265, 0.19, 0.18, 0.64]); axs[1].set_position([0.755, 0.19, 0.10, 0.64])
ax = axs[0]; ref(ax, False)
R = [('Time-of-day pattern common to all\nstations, before adding traffic volume', a0.rr, a0.lo_robust, a0.hi_robust, GRAY, False), ('Time-of-day pattern common to all\nstations, after adding traffic volume', a1.rr, a1.lo_robust, a1.hi_robust, GRAY, True), None,
     ('Pattern by station and day of the week,\nbefore adding traffic volume', f0.point, f0.lo_pct, f0.hi_pct, BLUE, False), ('Pattern by station and day of the week,\nafter adding traffic volume (main model)', ba.point, ba.lo_pct, ba.hi_pct, BLUE, True), None,
     ('Traffic volume ratio (pattern by\nstation and day of the week)', vol.rr, vol.lo_robust, vol.hi_robust, ORANGE, True)]
ys = []; labs = []; y = 0
for it in R:
    if it is None: y += 0.5; continue
    lb, r, lo, hi, c, fill = it; pt(ax, -y, r, lo, hi, c, horizontal=True, filled=fill)
    ax.text(1.03, -y, fmt(r, lo, hi, 3), transform=ax.get_yaxis_transform(), va='center', ha='left', fontsize=6.5, color=INK, clip_on=False); ys.append(-y); labs.append(lb); y += 1
ax.set_yticks(ys); ax.set_yticklabels(labs); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False); ax.set_xlim(0.98, 1.21); ax.set_ylim(-y + 0.45, 0.65)
ax.grid(axis='x', color=GRID, lw=LW); ax.set_axisbelow(True); ax.set_xlabel('Ratio (full sunshine versus\n<30 min of sunshine in the hour)'); head(f, ax, 'a', 'All injury crashes: before and after adding traffic volume', 0.012, dy=0.07)
ax.text(1.03, 0.98, 'Ratio (95% CI)', transform=ax.transAxes, fontsize=6.5, color=INK, ha='left', va='bottom', clip_on=False)
ax = axs[1]; ref(ax, False)
R = [('All injury crashes', ba.point, ba.lo_pct, ba.hi_pct), ('Collisions between\nfour-wheeled vehicles', bc.point, bc.lo_pct, bc.hi_pct)]
for i, (lb, r, lo, hi) in enumerate(R):
    pt(ax, -i, r, lo, hi, BLUE, horizontal=True, ms=5); ax.text(1.05, -i, fmt(r, lo, hi, 3), transform=ax.get_yaxis_transform(), va='center', ha='left', fontsize=6.5, color=INK, clip_on=False)
ax.set_yticks([0, -1]); ax.set_yticklabels([x[0] for x in R]); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False); ax.set_xlim(0.98, 1.21); ax.set_ylim(-1.9, 0.9)
ax.grid(axis='x', color=GRID, lw=LW); ax.set_axisbelow(True); ax.set_xlabel('Rate ratio adjusted for hourly\nmotor vehicle traffic volume'); head(f, ax, 'b', 'Main model by outcome', 0.605, dy=0.07)
ax.text(1.05, 0.98, 'RR (95% CI)', transform=ax.transAxes, fontsize=6.5, color=INK, ha='left', va='bottom', clip_on=False); ax.set_xticks([1.0, 1.1, 1.2])
save(f, 'Fig3')

# ---------- Fig. 4 (single column, 88 mm) ----------
TM = pd.read_csv(D + 'temperature_metrics.csv'); t = TM[TM.outcome == 'all']
f, ax = plt.subplots(figsize=(88 * MM, 86 * MM), gridspec_kw=dict(left=0.205, right=0.975, top=0.965, bottom=0.29)); ref(ax)
M = [('Daily maximum temperature', 'Daily maximum\ntemperature'), ('Daily mean temperature', 'Daily mean\ntemperature'), ('Daily minimum temperature', 'Daily minimum\ntemperature')]
ax.errorbar([], [], fmt='o', color=GRAY, ms=4.5, mfc='white', mew=1.0, label='Before adjustment for sunshine duration'); ax.errorbar([], [], fmt='o', color=BLUE, ms=4.5, label='After adjustment for sunshine duration')
box = dict(fc='white', ec='none', pad=0.8)
for i, (k, lb) in enumerate(M):
    b = t[(t.metric == k) & (t.adjusted_for_sunshine == False)].iloc[0]; a = t[(t.metric == k) & (t.adjusted_for_sunshine == True)].iloc[0]; rho = b.correlation_with_sunshine
    pt(ax, i - 0.14, b.rr, b.lo, b.hi, GRAY, filled=False); pt(ax, i + 0.14, a.rr, a.lo, a.hi, BLUE)
    ax.text(i - 0.22, b.rr, f'{b.rr:.3f}', ha='right', va='center', fontsize=6.5, color=INK, bbox=box, zorder=2)
    ax.text(i + 0.22, a.rr, f'{a.rr:.3f}', ha='left', va='center', fontsize=6.5, color=INK, bbox=box, zorder=2)
    M[i] = (k, f'{lb}\n{b.p95:.1f} versus\n{b['median']:.1f} °C')
    ax.text(i, -0.345, f'{rho:+.2f}'.replace('-', '−'), transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=6.5, color=INK)
ax.text(1, -0.285, 'Correlation with sunshine duration', transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=6.5, color=INK)
ax.set_xticks(range(3)); ax.set_xticklabels([m[1] for m in M]); ax.set_xlim(-0.62, 2.62); ax.set_ylim(0.92, 1.158); ax.set_yticks(np.arange(0.925, 1.126, 0.025))
ax.set_ylabel('Rate ratio of injury crashes\n(95th percentile versus median)'); ax.grid(axis='y', color=GRID, lw=LW); ax.set_axisbelow(True); ax.legend(loc='upper right', handletextpad=0.2, borderaxespad=0.1, **LEG)
save(f, 'Fig4')

# ---------- Supplementary Fig. 1 (double column, 180 mm) ----------
MS = pd.read_csv(D + 'monthly_per_hour.csv'); MS = MS[MS.analysis == 'Main specification'].set_index(['outcome', 'month'])
f, ax = plt.subplots(figsize=(180 * MM, 80 * MM), gridspec_kw=dict(left=0.085, right=0.985, top=0.93, bottom=0.13)); ref(ax)
ax.errorbar([], [], fmt='o', color=BLUE, ms=4.5, label='All injury crashes'); ax.errorbar([], [], fmt='o', color=GRAY, ms=4.5, mfc='white', mew=1.0, label='Nighttime injury crashes (20:00–05:59)')
for m in range(1, 13):
    a = MS.loc[('all', m)]; n = MS.loc[('night', m)]
    pt(ax, m - 0.14, a.rr, a.lo, a.hi, BLUE); pt(ax, m + 0.14, n.rr, n.lo, n.hi, GRAY, filled=False)
for x0, x1, lb in [(4.6, 9.4, 'Main analysis'), (9.6, 10.4, 'Validation')]:
    ax.plot([x0, x1], [1.0345, 1.0345], color=INK2, lw=LW, solid_capstyle='butt'); ax.text((x0 + x1) / 2, 1.0355, lb, ha='center', va='bottom', fontsize=6.5, color=INK)
ax.set_xticks(range(1, 13)); ax.set_xticklabels(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']); ax.set_xlim(0.4, 12.6); ax.set_ylim(0.965, 1.04)
ax.set_xlabel('Month'); ax.set_ylabel('Rate ratio of injury crashes\nper 1 h of sunshine'); ax.grid(axis='y', color=GRID, lw=LW); ax.set_axisbelow(True)
ax.legend(loc='lower left', handletextpad=0.2, borderaxespad=0.3, ncol=2, columnspacing=1.5, **LEG)
save(f, 'SupplementaryFig1')
print('ok')
