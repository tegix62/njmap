#!/usr/bin/env python3
"""Clear the surveyed meshes of pieces that are not the building: neighbours' walls caught when a tower was cut out of the city model.

  python3 tools/clean_meshes.py [--write]      (without --write: only says what it would do.)   Needs: pip install numpy scipy
Two rules, for data/tower-meshes.json and data/landmark-meshes.json, never for models made by hand:
  1. an upright wall ends where the roofs beside it (within 2.5 m) end: what stands more than 5 m over them is cut off, a wall with no roof at all goes;
  2. a body of its own more than 15 m off the main one goes.
Masts, spires and sloped crowns have surfaces of their own and stay. Run it after tools/extract_meshes.py and tools/extract_osm_meshes.py.
"""
import base64, json, os, sys
from multiprocessing import Pool
import numpy as np
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools/checks'))
from mesh_strays import load, bodies, area
KEEP = {'New York Times Building', 'Tower -73.9676,40.7616'}      # its screens do stand 20 m over the roof; the round court of 731 Lexington has no roof
TRIM = {'Tower -73.9850,40.7548': (-23.5, 48.0)}          # a sliver of its western neighbour, roof and all: nothing over so many metres west of here
b64 = lambda a: base64.b64encode(a.tobytes()).decode()


def dense(P, T, step=1.0):
    out = []
    for a, b, c in P[T]:
        n = int(np.clip(np.ceil(max(np.linalg.norm((b - a)[:2]), np.linalg.norm((c - a)[:2]), np.linalg.norm((c - b)[:2])) / step), 1, 120))
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = i + j <= n; out.append(a + np.outer(i[m] / n, b - a) + np.outer(j[m] / n, c - a))
    return np.concatenate(out)


def clean(t):
    if t.get('src') == 'model' or t['n'] in KEEP: return t, ''
    P, T = load(t); P = P.copy(); C = np.frombuffer(base64.b64decode(t['c']), np.uint8).reshape(-1, 3); say = []
    if t['n'] in TRIM:
        x, z = TRIM[t['n']]; m = (P[:, 0] < x) & (P[:, 2] > z)
        if m.any(): P[m, 2] = z; say.append('a sliver trimmed')
    N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); L = np.linalg.norm(N, axis=1); wall = np.abs(N[:, 2]) < 0.02 * L.clip(1e-9)
    R = dense(P, T[~wall]); tr = cKDTree(R[:, :2]); keep = np.ones(len(T), bool); V, K, F = list(map(tuple, P)), list(map(tuple, C)), T.copy(); cut = 0
    for k in np.where(wall)[0]:
        q = P[T[k]]; top = q[:, 2].max(); lo, hi = q[:, :2].min(0), q[:, :2].max(0); d = np.linalg.norm(hi - lo)
        a = q[np.argmin(q[:, :2] @ (hi - lo + 1e-6))][:2]; b = q[np.argmax(((q[:, :2] - a) ** 2).sum(1))][:2]
        line = a + np.linspace(0, 1, max(2, int(d) + 1))[:, None] * (b - a)
        near = np.unique(np.concatenate([np.array(x, int) for x in tr.query_ball_point(line, 2.5)]))
        roof = R[near, 2].max() if len(near) else -1
        if top <= roof + 5: continue
        cut += L[k] / 2
        if roof < 0 or q[:, 2].min() >= roof: keep[k] = False; continue
        for j in range(3):
            v = q[j].copy(); v[2] = min(v[2], roof); F[k, j] = len(V); V.append(tuple(v)); K.append(tuple(C[T[k, j]]))
    P2, T2 = np.array(V), F[keep]
    if cut > 1: say.append(f'{cut:.0f} m2 of loose wall')
    bs, Q, own = bodies(P2, T2); bs.sort(key=lambda b: -area(P2, T2[b])); main = cKDTree(Q[np.isin(own, bs[0])]); ok = [bs[0]]
    for b in bs[1:]:
        g = main.query(Q[np.isin(own, b)])[0].min()
        if g > 15: say.append(f'a body of {len(b)} triangles {g:.0f} m off')
        else: ok.append(b)
    if not say: return t, ''
    T2 = T2[np.sort(np.concatenate(ok))]; used, idx = np.unique(T2, return_inverse=True); key = np.c_[np.round(P2[used] * 10), np.array(K)[used]].astype(int)
    u, inv = np.unique(key, axis=0, return_inverse=True); I = inv.ravel()[idx.ravel()].reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    o = dict(t); o['p'], o['c'], o['i'] = b64(u[:, :3].astype(np.int16)), b64(u[:, 3:].astype(np.uint8)), b64(I.astype(np.uint16)); h = u[:, 2].max() / 10
    if abs(h - t['h']) > 1: say.append(f"height {t['h']} -> {h}"); o['h'] = round(float(h), 1)
    if 'tris' in t: o['tris'] = len(I)
    return o, '; '.join(say)


if __name__ == '__main__':
    for f in ('tower-meshes', 'landmark-meshes'):
        p = os.path.join(ROOT, 'data', f + '.json'); d = json.load(open(p))
        with Pool() as pool: r = pool.map(clean, d['t'])
        for t, s in r:
            if s: print(f"{t['n']}: {s}")
        if '--write' in sys.argv: d['t'] = [t for t, _ in r]; json.dump(d, open(p, 'w'), separators=(',', ':'))
