#!/usr/bin/env python3
"""Find broken landmark models: pieces that float away from the building, and models that are mostly missing (a few loose walls).

  python3 tools/checks/mesh_strays.py [gap in metres, default 3]       Needs: pip install numpy scipy
A neighbour's wall that touches the building is not found: look at the contact sheets (model-sheet.cjs nyc, anon) for those.
A piece is a set of triangles joined through shared corners; pieces nearer than the gap to each other (their surfaces sampled) are one body.
Printed: every body apart from the main one, how far it is off, and models whose walls enclose little (open sides).
"""
import base64, json, os, sys
from multiprocessing import Pool
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAP = 3.0


def load(t):
    return np.frombuffer(base64.b64decode(t['p']), np.int16).reshape(-1, 3) / 10, np.frombuffer(base64.b64decode(t['i']), np.uint16).reshape(-1, 3).astype(int)


def sample(P, T, step=2.0):
    """Points over the triangles about step metres apart, and which triangle each is on."""
    out, own = [], []
    for k, (a, b, c) in enumerate(P[T]):
        n = int(min(40, max(1, np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step))))
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = i + j <= n; u, v = i[m] / n, j[m] / n
        out.append(a + np.outer(u, b - a) + np.outer(v, c - a)); own.append(np.full(m.sum(), k))
    return np.concatenate(out), np.concatenate(own)


def bodies(P, T):
    _, w = np.unique(np.round(P, 1), axis=0, return_inverse=True); W = w.ravel()[T]; n = W.max() + 1
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]]])
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1][W[:, 0]]
    ids, lab = np.unique(lab, return_inverse=True); Q, own = sample(P, T); L = lab[own]; k = len(ids)
    if k == 1: return [np.arange(len(T))], Q, own
    pr = cKDTree(Q).query_pairs(GAP, output_type='ndarray') if len(Q) < 60000 else np.concatenate([np.c_[np.repeat(np.arange(len(Q)), 12), cKDTree(Q).query(Q, 12)[1].ravel()]])
    if len(Q) >= 60000: pr = pr[np.linalg.norm(Q[pr[:, 0]] - Q[pr[:, 1]], axis=1) <= GAP]
    a, b = L[pr[:, 0]], L[pr[:, 1]]; m = a != b
    g = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), (k, k)), False)[1][lab]
    return [np.where(g == x)[0] for x in np.unique(g)], Q, own


def area(P, T): return np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum() / 2


def report(t):
    P, T = load(t); bs, Q, own = bodies(P, T); bs.sort(key=lambda b: -area(P, T[b])); say = []
    main = cKDTree(Q[np.isin(own, bs[0])])
    for b in bs[1:]:
        q = Q[np.isin(own, b)]; d = main.query(q)[0].min(); lo, hi = q.min(0), q.max(0)
        say.append(f'{len(b)} tris {d:.0f} m off, size {hi[0]-lo[0]:.0f}x{hi[1]-lo[1]:.0f}x{hi[2]-lo[2]:.0f}, z {lo[2]:.0f}..{hi[2]:.0f}')
    N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); up = np.abs(N[:, 2]) > 0.7 * np.linalg.norm(N, axis=1).clip(1e-9)
    fp = np.array(t['fp']).reshape(-1, 2) / 10 if t.get('fp') and len(t['fp']) > 5 else None
    if fp is not None:
        x, y = fp.T; A = abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2; roof = np.abs(N[up, 2]).sum() / 2
        if roof < 0.6 * A: say.append(f'roofs cover {100 * roof / A:.0f}% of the footprint')
    if len(T) < 100 and not t['n'].startswith('Tower -'): say.append(f'only {len(T)} triangles')
    return say and f"{t['n']} [{t.get('src','survey')}]: " + '; '.join(say[:6]) + (f' (+{len(say) - 6} more)' if len(say) > 6 else '')


if __name__ == '__main__':
    if len(sys.argv) > 1: GAP = float(sys.argv[1])
    ts = [t for f in ('tower-meshes', 'landmark-meshes', 'nj-landmark-meshes') for t in json.load(open(os.path.join(ROOT, 'data', f + '.json')))['t']]
    with Pool() as pool: rs = [r for r in pool.imap(report, ts) if r]
    print('\n'.join(rs)); print(len(rs), 'of', len(ts), 'to look at')
