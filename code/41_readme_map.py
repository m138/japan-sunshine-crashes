"""Maps for the README: weather stations colored by (a) the rate ratio per 1 h of sunshine in their prefecture and
(b) the mean daily sunshine duration at the station, side by side.

Reads docs/map_data.json (made by 40_prefecture_analysis.py) and docs/land.geojson (generalized municipal polygons of the
2020 Population Census, used as the land background). Output: docs/images/map_crashes_sunshine.png.
"""
import json, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOCS = os.path.join(ROOT, 'docs')
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({'font.family': next(f for f in ('Arial', 'Liberation Sans', 'Helvetica', 'DejaVu Sans') if f in have), 'font.size': 10, 'text.color': '#000000'})
D = json.load(open(os.path.join(DOCS, 'map_data.json'), encoding='utf-8'))
rings = []
for f in json.load(open(os.path.join(DOCS, 'land.geojson')))['features']:
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings += [np.asarray(p[0]) for p in polys]

BINS = [1.25, 1.5, 1.75, 2.0, 2.5]                                  # percent more crashes per 1 h of sunshine
COLS = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#104281']
LABS = ['<1.25%', '1.25–1.5%', '1.5–1.75%', '1.75–2.0%', '2.0–2.5%', '≥2.5%']
SUN_BINS = [5.0, 5.4, 5.8, 6.2, 6.6]                                # mean daily sunshine duration (h), same classes as the interactive map
SUN_COLS = ['#fcefb4', '#f7d667', '#efb82f', '#dc930f', '#b56b07', '#7a4503']
SUN_LABS = ['<5.0 h', '5.0–5.4 h', '5.4–5.8 h', '5.8–6.2 h', '6.2–6.6 h', '≥6.6 h']
S = D['stations']
lon = np.array([s['lon'] for s in S]); lat = np.array([s['lat'] for s in S]); n = np.array([s['c'][0] for s in S])
pct = np.array([100 * (D['prefectures'][s['p']]['est']['all'][0] - 1) for s in S])
sun = np.array([s['sun'] for s in S])
cls = lambda v, b: np.searchsorted(b, v, side='right')
size = lambda v: 4 + 0.011 * np.asarray(v, float)                  # marker area (points squared)
ASPECT = 1 / np.cos(np.radians(36))


def draw(a, box, col):
    a.add_collection(PolyCollection(rings, facecolors='#e6e7ea', edgecolors='none'))
    o = np.argsort(-n)
    a.scatter(lon[o], lat[o], s=size(n[o]), c=[col[i] for i in o], edgecolors='white', linewidths=0.4, zorder=3)
    a.set_xlim(box[0], box[1]); a.set_ylim(box[2], box[3]); a.set_aspect(ASPECT); a.set_axis_off()


PANELS = [('a', 'More crashes per additional hour of sunshine', 'More crashes per additional\nhour of sunshine (prefecture)', cls(pct, BINS), COLS, LABS),
          ('b', 'Mean daily sunshine duration', 'Mean daily sunshine duration\nat the station, May–September', cls(sun, SUN_BINS), SUN_COLS, SUN_LABS)]
fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.6)); fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01, wspace=0.03)
for ax, (letter, title, legend_title, k, cols, labs) in zip(axes, PANELS):
    col = [cols[i] for i in k]
    draw(ax, (128.5, 146.2, 30.0, 45.8), col)
    ia = ax.inset_axes([0.03, 0.66, 0.2, 0.24]); draw(ia, (127.55, 128.4, 26.0, 26.95), col)
    ia.add_patch(Rectangle((0, 0), 1, 1, transform=ia.transAxes, fill=False, ec='#8a8f98', lw=0.6)); ia.set_title('Okinawa Island', fontsize=9, pad=3)
    ax.text(0.0, 1.02, letter, transform=ax.transAxes, fontsize=13, fontweight='bold', va='bottom'); ax.text(0.055, 1.02, title, transform=ax.transAxes, fontsize=11.5, va='bottom')
    h1 = [Patch(fc=cols[i], ec='none', label=labs[i]) for i in sorted(set(int(i) for i in k))]
    l1 = ax.legend(handles=h1, title=legend_title, loc='upper left', bbox_to_anchor=(0.0, 0.62), frameon=False, fontsize=9, title_fontsize=9, alignment='left')
    ax.add_artist(l1)
    h2 = [Line2D([], [], marker='o', ls='', mfc=cols[1], mec='white', ms=np.sqrt(size(v)), label=f'{v:,}') for v in (500, 5000, 20000)]
    ax.legend(handles=h2, title='Injury crashes at the station,\nMay–September 2019–2025', loc='lower right', bbox_to_anchor=(1.0, 0.03), frameon=False, fontsize=9, title_fontsize=9, alignment='left', labelspacing=1.1)
os.makedirs(os.path.join(DOCS, 'images'), exist_ok=True)
fig.savefig(os.path.join(DOCS, 'images', 'map_crashes_sunshine.png'), dpi=200, bbox_inches='tight', facecolor='white')
print('stations by class of sunshine duration', {SUN_LABS[i]: int((cls(sun, SUN_BINS) == i).sum()) for i in range(6)}, 'range', sun.min(), sun.max())
print('correlation between the estimate of the prefecture and mean sunshine duration (stations)', round(float(np.corrcoef(pct, sun)[0, 1]), 2))
