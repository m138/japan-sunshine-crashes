"""Make jma_stations.csv, the list of JMA stations, from the station selection pages of the past weather data search.

Columns: prec (forecast region number), kind (s = meteorological observatory or special automated weather station, a = AMeDAS station),
block (station number), name, kana, lat, lon (degrees), h (elevation, m), f_tem (1 if temperature is observed), end_y (last year of observation; 9999 = in operation).
The list in this folder was retrieved in November 2026.
"""
import csv, os, re, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
top = subprocess.run(['curl', '-s', '-m', '30', 'https://www.data.jma.go.jp/stats/etrn/select/prefecture00.php'], capture_output=True, text=True).stdout
rows = {}
for p in sorted(set(re.findall(r'prec_no=(\d+)', top))):
    h = subprocess.run(['curl', '-s', '-m', '30', f'https://www.data.jma.go.jp/stats/etrn/select/prefecture.php?prec_no={p}'], capture_output=True, text=True).stdout
    for m in re.findall(r"viewPoint\(('[^)]*)\)", h):
        f = [x.strip("'") for x in m.split("','")]
        if len(f) < 17: continue
        rows[(f[0], f[1])] = [p] + f[:4] + [int(f[4]) + float(f[5]) / 60, int(f[6]) + float(f[7]) / 60, f[8], f[11], f[15]]
    time.sleep(0.3)
with open(os.path.join(HERE, 'jma_stations.csv'), 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['prec', 'kind', 'block', 'name', 'kana', 'lat', 'lon', 'h', 'f_tem', 'end_y'])
    for r in rows.values(): w.writerow(r)
print(len(rows))
