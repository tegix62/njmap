#!/usr/bin/env python3
"""Put a New Jersey landmark on its right building in data/nj-landmark-city.json and data/nj-landmarks.json, without rebuilding them (the scans that
tools/build_nj_landmarks.py reads are gone). MOVES: name -> (lon, lat of the right building, its height, the height of the building it had been on).
Done once on 2026-12-24, after a check against the named buildings of Overture. Then: tools/landmark_shapes.py "Name" ...

  python3 tools/move_nj_landmarks.py [folder with riv-building.pkl and riv-segment.pkl: the buildings and streets missing round Riverside Square]
"""
import json, math, os, pickle, sys
from shapely import wkb
from shapely.geometry import Polygon, Point
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVES = {   # heights: the 2014 LiDAR's, but 30 Hudson Street and the National Newark Building as published; 10 where the building is newer than the flight
    'Goldman Sachs Tower': (-74.034, 40.71305, 238, 10), 'National Newark Building': (-74.17078, 40.73668, 142, 110), 'Newark Public Library': (-74.17072, 40.74458, 23.4, 22.2),
    'Hudson County Courthouse': (-74.0575, 40.73163, 47.6, 23.5), 'Bergen Performing Arts Center': (-73.97513, 40.89543, 17.5, 5.7), 'Port Imperial': (-74.01067, 40.77666, 11.9, 19),
    'Riverside Square': (-74.03058, 40.90639, 15.5, 8.6), 'Edison Laboratory (national park)': (-74.23375, 40.78372, 16, 10),
}
p = os.path.join(ROOT, 'data/nj-landmark-city.json'); d = json.load(open(p)); O, S = d['o'], d['s']
lp = os.path.join(ROOT, 'data/nj-landmarks.json'); L = json.load(open(lp))


def ring(b, k0=2):
    x = y = 0; o = []
    for k in range(k0, len(b), 2): x += b[k]; y += b[k + 1]; o.append((O[0] + x / S, O[1] + y / S))
    return o


def enc(c):
    o, x, y = [], 0, 0
    for lo, la in c: nx, ny = round((lo - O[0]) * S), round((la - O[1]) * S); o += [nx - x, ny - y]; x, y = nx, ny
    return o


if len(sys.argv) > 1:
    have = [Polygon(ring(b)).buffer(0) for b in d['b']]; have = [g for g in have if abs(g.centroid.x + 74.0306) < .02 and abs(g.centroid.y - 40.9064) < .02]; c0 = MOVES['Riverside Square']; nb = ns = 0
    far = lambda q: math.hypot((q.x - c0[0]) * 84100, (q.y - c0[1]) * 111000)
    for r in pickle.load(open(os.path.join(sys.argv[1], 'riv-building.pkl'), 'rb')):
        g = wkb.loads(r[5])
        for g in getattr(g, 'geoms', [g]):
            c = g.representative_point(); a = g.area * 84100 * 111000; h = r[3] or (7 if a < 600 else 10)
            if far(c) > 480 or any(q.contains(c) for q in have) or a < 30 and h < 5: continue
            d['b'].append([round(h, 1), 0, *enc(list(g.simplify(.8 / 84100).exterior.coords)[:-1])]); nb += 1
    seen = {(d['names'][s[0]], round(q.x, 4), round(q.y, 4)) for s in d['segs'] if len(s) >= 5 for q in [__import__('shapely').LineString(ring(s, 1)).interpolate(.5, normalized=True)]}
    for r in pickle.load(open(os.path.join(sys.argv[1], 'riv-segment.pkl'), 'rb')):
        g = wkb.loads(r[5])
        if not r[0] or r[7] != 'road' or r[6] in ('driveway', 'parking_aisle', 'alley') or g.geom_type != 'LineString': continue
        m = g.interpolate(.5, normalized=True); k = (r[0], round(m.x, 4), round(m.y, 4))
        if far(m) > 576 or k in seen: continue
        if r[0] not in d['names']: d['names'].append(r[0])
        d['segs'].append([d['names'].index(r[0]), *enc(list(g.simplify(1 / 84100).coords))]); ns += 1
    print('round Riverside Square:', nb, 'buildings,', ns, 'street blocks added')
R = [Polygon(ring(b)).buffer(0) for b in d['b']]; off = set()
for l in L:
    if l['n'] not in MOVES: continue
    lo, la, h, was = MOVES[l['n']]; at = Point(lo, la); old = min((j for j, b in enumerate(d['b']) if b[1]), key=lambda j: R[j].centroid.distance(Point(l['p'])))
    new = max((j for j in range(len(R)) if R[j].distance(at) < 1e-5), key=lambda j: R[j].area)
    if new == old: print(l['n'], 'is there already'); continue
    d['b'][old][:2] = [was, 0]; off.add(old); d['b'][new][:2] = [h, 1]; c = R[new].centroid
    print(f"{l['n']}: building {old} -> {new}, {Point(l['p']).distance(c) * 95000:.0f} m"); l.update(p=[round(c.x, 6), round(c.y, 6)], h=h)
d['g'] = [g for g in d['g'] if g[0] not in off]
json.dump(d, open(p, 'w'), separators=(',', ':')); json.dump(L, open(lp, 'w'), ensure_ascii=False, separators=(',', ':'))
