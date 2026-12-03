"""Map for the README: weather stations colored by the rate ratio per 1 h of sunshine in their prefecture.

Reads docs/map_data.json (made by 40_prefecture_analysis.py) and docs/land.geojson (generalized municipal polygons of the
2020 Population Census, used as the land background). Output: docs/images/map_prefecture.png.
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
plt.rcParams.update({'font.family': next(f for f in ('Arial', 'Liberation Sans', 'Helvetica', 'DejaVu Sans') if f in have), 'font.size': 9})
D = json.load(open(os.path.join(DOCS, 'map_data.json'), encoding='utf-8'))
rings = []
for f in json.load(open(os.path.join(DOCS, 'land.geojson')))['features']:
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings += [np.asarray(p[0]) for p in polys]

BINS = [1.25, 1.5, 1.75, 2.0, 2.5]                                  # percent more crashes per 1 h of sunshine
COLS = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#104281']
LABS = ['<1.25%', '1.25–1.5%', '1.5–1.75%', '1.75–2.0%', '2.0–2.5%', '≥2.5%']
S = D['stations']
lon = np.array([s['lon'] for s in S]); lat = np.array([s['lat'] for s in S]); n = np.array([s['c'][0] for s in S])
pct = np.array([100 * (D['prefectures'][s['p']]['est']['all'][0] - 1) for s in S])
col = [COLS[int(np.searchsorted(BINS, v, side='right'))] for v in pct]
size = lambda v: 4 + 0.011 * np.asarray(v, float)                  # marker area (points squared)
ASPECT = 1 / np.cos(np.radians(36))


def draw(a, box):
    a.add_collection(PolyCollection(rings, facecolors='#e6e7ea', edgecolors='none'))
    o = np.argsort(-n)
    a.scatter(lon[o], lat[o], s=size(n[o]), c=[col[i] for i in o], edgecolors='white', linewidths=0.4, zorder=3)
    a.set_xlim(box[0], box[1]); a.set_ylim(box[2], box[3]); a.set_aspect(ASPECT); a.set_axis_off()


fig, ax = plt.subplots(figsize=(6.5, 7))
draw(ax, (128.5, 146.2, 30.0, 45.8))
ia = ax.inset_axes([0.03, 0.68, 0.2, 0.24]); draw(ia, (127.55, 128.4, 26.0, 26.95))
ia.add_patch(Rectangle((0, 0), 1, 1, transform=ia.transAxes, fill=False, ec='#8a8f98', lw=0.6)); ia.set_title('Okinawa Island', fontsize=8, pad=3)
used = sorted({int(np.searchsorted(BINS, v, side='right')) for v in pct})
h1 = [Patch(fc=COLS[i], ec='none', label=LABS[i]) for i in used]
l1 = ax.legend(handles=h1, title='More crashes per additional\nhour of sunshine (prefecture)', loc='upper left', bbox_to_anchor=(0.0, 0.63), frameon=False, fontsize=8, title_fontsize=8, alignment='left')
ax.add_artist(l1)
h2 = [Line2D([], [], marker='o', ls='', mfc='#9ec5f4', mec='white', ms=np.sqrt(size(v)), label=f'{v:,}') for v in (500, 5000, 20000)]
ax.legend(handles=h2, title='Injury crashes at the station,\nMay–September 2019–2025', loc='lower right', bbox_to_anchor=(1.0, 0.03), frameon=False, fontsize=8, title_fontsize=8, alignment='left', labelspacing=1.1)
os.makedirs(os.path.join(DOCS, 'images'), exist_ok=True)
fig.savefig(os.path.join(DOCS, 'images', 'map_prefecture.png'), dpi=200, bbox_inches='tight', facecolor='white')
print('prefectures by class', {LABS[i]: int(sum(1 for p in D['prefectures'].values() if int(np.searchsorted(BINS, 100 * (p['est']['all'][0] - 1), side='right')) == i)) for i in used})
