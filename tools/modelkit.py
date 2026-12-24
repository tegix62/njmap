"""A small kit for modelling a landmark by hand, in metres, and packing it as the mesh js/meshes.js draws.

A Model has a place (lon, lat), and an angle: its own u axis, in degrees anticlockwise from east, so walls run along u and v whatever way
the building faces. Colours belong to faces; the renderer shades them flat. Details on a wall (windows, arches) are panels standing OFF metres
proud of it, enough for a phone's depth buffer.   Needs: pip install numpy shapely mapbox-earcut
"""
import base64, json, math, os, re
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union

OFF = 0.3


def ccw(ring):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1]))
    return list(ring) if a > 0 else list(ring)[::-1]


def rect(u0, u1, v0, v1): return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def disc(cu, cv, r, n=24, turn=0.0):
    return [(cu + r * math.cos(2 * math.pi * (k + turn) / n), cv + r * math.sin(2 * math.pi * (k + turn) / n)) for k in range(n)]


def chamfer(u0, u1, v0, v1, c): return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]


def squircle(a, b, p, n=96, cu=0, cv=0):
    """A rounded rectangle (superellipse): half sizes a and b, squarer as p grows."""
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n
        c, s = math.cos(t), math.sin(t)
        r = (abs(c / a) ** p + abs(s / b) ** p) ** (-1 / p)
        out.append((cu + r * c, cv + r * s))
    return out


class Model:
    def __init__(self, name, lon, lat, ang=0.0, at=(0.0, 0.0)):
        self.n, self.lon, self.lat, self.at = name, lon, lat, at
        self.c, self.s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        self.v, self.vi, self.cols, self.tri, self.foot = [], {}, [], [], []; self.look = None

    def keep(self):
        """Save the city model's shape of this building in tools/city-shapes/, if that has not been done, before anything replaces it in data/."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); p = os.path.join(root, 'tools/city-shapes', re.sub(r'[^a-z0-9]+', '-', self.n.lower()).strip('-') + '.json')
        if not os.path.exists(p):
            t = next(t for f in ('landmark-meshes', 'tower-meshes') for t in json.load(open(os.path.join(root, 'data', f + '.json')))['t'] if t['n'] == self.n)
            assert t.get('src') is None, f'{self.n}: the shape in data/ is no longer the city model'
            os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(t, open(p, 'w'), separators=(',', ':'))
        return p

    def city(self, col=None):
        """Start from the shape NYC Planning's 3D model has for this building (tools/city-shapes/), every corner exactly as surveyed; what is
        modelled after this only stands on it. The first time, the shape is saved there from data/landmark-meshes.json or data/tower-meshes.json.
        col: its stone's colour, if not the survey's (the shape stays the same)."""
        t = json.load(open(self.keep())); assert (t['lon'], t['lat']) == (self.lon, self.lat) and self.at == (0, 0), f"{self.n}: place it at {t['lon']}, {t['lat']}"
        g = lambda k, d, w: np.frombuffer(base64.b64decode(t[k]), d).reshape(-1, w).tolist(); n = len(self.v)
        self.v += [tuple(q) for q in g('p', np.int16, 3)]; self.cols += [tuple(col or q) for q in g('c', np.uint8, 3)]; self.tri += [tuple(n + k for k in q) for q in g('i', np.uint16, 3)]
        self.foot += [[self.uv(x / 10, y / 10) for x, y in zip(t['fp'][::2], t['fp'][1::2])]] if 'fp' in t else self.section(2)[:1]

    def section(self, z):
        """The outlines of what is modelled so far, cut at height z (u, v rings, anticlockwise, the largest first)."""
        z += 0.0437; L = []
        for t in self.tri:
            T = [(*self.uv(x / 10, y / 10), h / 10) for x, y, h in (self.v[k] for k in t)]
            c = [tuple(round(a[j] + (z - a[2]) / (b[2] - a[2]) * (b[j] - a[j]), 1) for j in (0, 1)) for a, b in zip(T, T[1:] + T[:1]) if (a[2] - z) * (b[2] - z) < 0]
            if len(c) == 2 and c[0] != c[1]: L.append(c)
        P = sorted(polygonize(unary_union([LineString(c) for c in L])), key=lambda g: -g.area)
        return [ccw(list(g.simplify(0.12).exterior.coords)[:-1]) for g in P]

    def uv(self, x, y):
        """Metres east and north of the place -> this model's u, v."""
        x, y = x - self.at[0], y - self.at[1]
        return (x * self.c + y * self.s, -x * self.s + y * self.c)

    # -- faces
    def _id(self, p, col):
        x = self.at[0] + p[0] * self.c - p[1] * self.s
        y = self.at[1] + p[0] * self.s + p[1] * self.c
        k = (round(x * 10), round(y * 10), round(p[2] * 10), tuple(col))
        if k not in self.vi:
            self.vi[k] = len(self.v)
            self.v.append(k[:3]); self.cols.append(k[3])
        return self.vi[k]

    def face(self, pts, col):
        """A flat or nearly flat convex face."""
        ids = [self._id(p, col) for p in pts]
        for i in range(1, len(ids) - 1):
            t = (ids[0], ids[i], ids[i + 1])
            if len(set(t)) == 3:
                self.tri.append(t)

    def cap(self, ring, z, col, holes=()):
        rings = [list(ring)] + [list(h) for h in holes]
        pts = [p for r in rings for p in r]
        idx = earcut.triangulate_float64(np.array(pts, float), np.array(np.cumsum([len(r) for r in rings]), np.uint32))
        for k in range(0, len(idx), 3):
            self.face([(*pts[i], z) for i in idx[k:k + 3]], col)

    def loft(self, r0, z0, r1, z1, col):
        """The skin between two rings with the same number of points. col can be a function of the segment number, z0 / z1 of the point."""
        n = len(r0)
        f = lambda z, p: z(p) if callable(z) else z
        for i in range(n):
            j = (i + 1) % n
            self.face([(*r0[i], f(z0, r0[i])), (*r0[j], f(z0, r0[j])), (*r1[j], f(z1, r1[j])), (*r1[i], f(z1, r1[i]))], col(i) if callable(col) else col)

    # -- solids
    def prism(self, ring, z0, z1, col, top=None):
        ring = ccw(ring)
        if z0 < 1: self.foot.append(ring)
        self.loft(ring, z0, ring, z1, col)
        if top is not False: self.cap(ring, z1, top or col)
        return ring

    def box(self, u0, u1, v0, v1, z0, z1, col, top=None): return self.prism(rect(u0, u1, v0, v1), z0, z1, col, top)

    def parapet(self, ring, z, h, w, col, roof):
        """A flat roof with a raised edge: ring's walls up to z + h, a rim w wide, the roof at z."""
        ring = ccw(ring)
        inner = Polygon(ring).buffer(-w, join_style=2)
        self.loft(ring, z, ring, z + h, col)
        for g in getattr(inner, 'geoms', [inner]):
            q = ccw(list(g.exterior.coords)[:-1])
            self.loft(q, z, q, z + h, col); self.cap(q, z, roof)
            self.cap(ring, z + h, col, [q])

    def cbox(self, u0, u1, v0, v1, z0, z1, col, slope, top, c=3.0, inset=5.0, drop=4.0):
        """A glass box with cut corners and a sloping shoulder up to its roof (the Javits)."""
        a, b = chamfer(u0, u1, v0, v1, c), chamfer(u0 + inset, u1 - inset, v0 + inset, v1 - inset, c * 0.6)
        if z0 < 1: self.foot.append(a)
        self.loft(a, z0, a, z1 - drop, col); self.loft(a, z1 - drop, b, z1, slope); self.cap(b, z1, top)

    def slab(self, g, z0, z1, col, top, bevel=2.0, slope=None, corner=None):
        """Walls and a flat roof over a shape (shapely, any outline), its corners cut and its top edge bevelled at 45 degrees."""
        c = bevel * 0.8 if corner is None else corner
        if c: g = g.buffer(-c, join_style=2).buffer(c, join_style=3)
        for q in getattr(g, 'geoms', [g]):
            r = ccw([(round(x, 3), round(y, 3)) for x, y in q.simplify(0.05).exterior.coords[:-1]])
            if z0 < 1: self.foot.append(r)
            self.loft(r, z0, r, z1 - bevel, col)
            if not bevel: self.cap(r, z1, top); continue
            n = Polygon(r).buffer(-bevel, join_style=2, mitre_limit=20)
            for i in getattr(n, 'geoms', [n]):
                k = ccw(list(i.exterior.coords)[:-1]); self.cap(k, z1, top)
                pts = r + k; low = len(r)
                idx = earcut.triangulate_float64(np.array(pts, float), np.array([low, len(pts)], np.uint32))
                for t in range(0, len(idx), 3): self.face([(*pts[j], z1 - bevel if j < low else z1) for j in idx[t:t + 3]], slope or col)

    def rev(self, cu, cv, prof, n=24, turn=0.0):
        """Turned on a lathe: prof is [(radius, z, colour of the skin up to the next one), ...]."""
        for (r0, z0, col), (r1, z1, _) in zip(prof, prof[1:]):
            self.loft(disc(cu, cv, max(r0, 0.01), n, turn), z0, disc(cu, cv, max(r1, 0.01), n, turn), z1, col)
        if prof[-1][0] > 0.05: self.cap(disc(cu, cv, prof[-1][0], n, turn), prof[-1][1], prof[-1][2])
        if prof[0][1] < 1: self.foot.append(disc(cu, cv, prof[0][0], n, turn))

    def dome(self, cu, cv, r, z, h, col, n=24, steps=7, neck=0.0):
        self.rev(cu, cv, [(r * math.cos(k / steps * math.pi / 2) if k < steps else neck, z + h * math.sin(k / steps * math.pi / 2), col) for k in range(steps + 1)], n)

    def spire(self, cu, cv, r, z0, z1, col, n=4, turn=0.5): self.rev(cu, cv, [(r, z0, col), (0, z1, col)], n, turn)

    def gable(self, u0, u1, v0, v1, z0, z1, roof, wall, along='u', eave=0.0):
        """A pitched roof, its ridge along u or v, with its end walls."""
        P = (lambda a, b, z: (a, b, z)) if along == 'u' else (lambda a, b, z: (b, a, z))
        a0, a1, b0, b1 = (u0, u1, v0, v1) if along == 'u' else (v0, v1, u0, u1)
        m = (b0 + b1) / 2
        dz = (z1 - z0) / (m - b0) * eave
        self.face([P(a0, b0 - eave, z0 - dz), P(a1, b0 - eave, z0 - dz), P(a1, m, z1), P(a0, m, z1)], roof)
        self.face([P(a0, b1 + eave, z0 - dz), P(a1, b1 + eave, z0 - dz), P(a1, m, z1), P(a0, m, z1)], roof)
        for a in (a0, a1): self.face([P(a, b0, z0), P(a, b1, z0), P(a, m, z1)], wall)

    def hip(self, u0, u1, v0, v1, z0, z1, col, inset=None, top=None):
        """A hipped or mansard roof: slopes in from every side by inset (default: to a ridge)."""
        w = min(u1 - u0, v1 - v0) / 2
        i = min(inset or w, w - 0.02)
        a, b = rect(u0, u1, v0, v1), rect(u0 + i, u1 - i, v0 + i, v1 - i)
        self.loft(a, z0, b, z1, col); self.cap(b, z1, top or col)

    def vault(self, u0, u1, v0, v1, z0, z1, roof, wall, along='u', n=16, flat=1.0):
        """A barrel roof (an arc through both eaves and the crown), its axis along u or v."""
        P = (lambda a, b, z: (a, b, z)) if along == 'u' else (lambda a, b, z: (b, a, z))
        a0, a1, b0, b1 = (u0, u1, v0, v1) if along == 'u' else (v0, v1, u0, u1)
        w, h = (b1 - b0) / 2, z1 - z0
        R = (w * w + h * h) / (2 * h); A = math.asin(min(1, w / R)) if h <= w else math.pi / 2
        arc = [((b0 + b1) / 2 + R * math.sin(A * t), z1 - R + R * math.cos(A * t)) for t in np.linspace(-1, 1, n + 1)]
        for (p, y), (q, z) in zip(arc, arc[1:]): self.face([P(a0, p, y), P(a1, p, y), P(a1, q, z), P(a0, q, z)], roof)
        for a in (a0, a1): self.face([P(a, p, y) for p, y in arc], wall)

    def cut(self, g, a0, a1, col, inner=None, along='v'):
        """An upright shape (shapely, in metres along the wall and up, with its openings as holes or notches) as thick as from a0 to a1: a real arch."""
        P = (lambda s, a, z: (s, a, z)) if along == 'v' else (lambda s, a, z: (a, s, z))
        for q in getattr(g, 'geoms', [g]):
            rings = [ccw(list(q.exterior.coords)[:-1])] + [ccw(list(h.coords)[:-1]) for h in q.interiors]; pts = [p for r in rings for p in r]
            idx = earcut.triangulate_float64(np.array(pts, float), np.array(np.cumsum([len(r) for r in rings]), np.uint32))
            for a in (a0, a1):
                for k in range(0, len(idx), 3): self.face([P(pts[i][0], a, pts[i][1]) for i in idx[k:k + 3]], col)
            for n, r in enumerate(rings):
                for p, q2 in zip(r, r[1:] + r[:1]):
                    under = inner and (n or (min(p[1], q2[1]) > 0.1 and max(p[1], q2[1]) < max(y for _, y in r) - 0.1) or p[0] == q2[0] and min(x for x, _ in r) < p[0] < max(x for x, _ in r))
                    self.face([P(p[0], a0, p[1]), P(q2[0], a0, q2[1]), P(q2[0], a1, q2[1]), P(p[0], a1, p[1])], inner if under else col)

    def rod(self, p, q, w, h, col, ends=True):
        """A square bar from p to q, w wide and h deep (a cable, a rib); w and h can be (at p, at q). ends=False leaves the ends open: one of a chain."""
        w, h = (x if isinstance(x, tuple) else (x, x) for x in (w, h)); p, q = np.array(p, float), np.array(q, float)
        d = q - p; d /= np.linalg.norm(d); s = np.cross(d, (0, 0, 1.0)); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 0.02 else np.array((1.0, 0, 0)); t = np.cross(s, d)
        A, B = ([tuple(o + s * a * w[k] / 2 + t * b * h[k] / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, o in enumerate((p, q)))
        for i in range(4): j = (i + 1) % 4; self.face([A[i], A[j], B[j], B[i]], col)
        if ends: self.face(A, col); self.face(B, col)

    # -- things on a wall. A wall is p -> q with the outside on its right (a ccw ring's own direction)
    def _on(self, p, q):
        d = math.dist(p, q); e = ((q[0] - p[0]) / d, (q[1] - p[1]) / d); o = (e[1], -e[0])
        return d, lambda s, z, off=OFF: (p[0] + e[0] * s + o[0] * off, p[1] + e[1] * s + o[1] * off, z)

    def panel(self, p, q, s0, s1, z0, z1, col, off=OFF):
        d, f = self._on(p, q); self.face([f(s0, z0, off), f(s1, z0, off), f(s1, z1, off), f(s0, z1, off)], col)

    def arch(self, p, q, s, w, z0, z1, col, off=OFF, pointed=False, n=8):
        """A round-headed (or pointed) opening, w wide, centred s along the wall, its head at z1."""
        d, f = self._on(p, q); r = w / 2
        if pointed: head = [(s + r, z1 - w), (s + r * 0.75, z1 - w * 0.5), (s, z1), (s - r * 0.75, z1 - w * 0.5), (s - r, z1 - w)]
        else: head = [(s + r * math.cos(math.pi * k / n), z1 - r + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        self.face([f(s - r, z0, off), f(s + r, z0, off)] + [f(a, b, off) for a, b in head], col)

    def disc_on(self, p, q, s, z, r, col, off=OFF, n=16):
        d, f = self._on(p, q); self.face([f(s + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n), off) for k in range(n)], col)

    def windows(self, p, q, zs, w, h, gap, col, margin=1.5, arched=False, off=OFF):
        """Rows of windows along a wall: their sills at zs, about gap metres apart."""
        d = math.dist(p, q); n = int((d - 2 * margin) // gap)
        if n < 1: return
        g = (d - 2 * margin) / n
        for z in zs:
            for k in range(n):
                s = margin + g * (k + 0.5)
                if arched: self.arch(p, q, s, w, z, z + h, col, off, n=5)
                else: self.panel(p, q, s - w / 2, s + w / 2, z, z + h, col, off)

    def allround(self, ring, *a, least=4.0, **k):
        ring = ccw(ring)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            if math.dist(p, q) >= least: self.windows(p, q, *a, **k)

    def cornice(self, ring, z, h, out, col):
        """A band that stands out from the wall."""
        g = Polygon(ring).buffer(out, join_style=2); r = ccw(list(g.exterior.coords)[:-1]); q = ccw(ring)
        self.loft(r, z, r, z + h, col)
        for y in (z, z + h): self.cap(r, y, col, [q])

    def column(self, cu, cv, r, z0, z1, col, n=8):
        cap = min(1.0, (z1 - z0) * 0.08)
        self.rev(cu, cv, [(r, z0, col), (r * 0.86, z1 - cap, col), (r * 1.3, z1 - cap, col), (r * 1.3, z1, col)], n, 0.5)

    def pediment(self, p, q, z0, z1, depth, col, field, roof=None):
        """A triangular gable standing depth metres out from the wall p -> q."""
        d, f = self._on(p, q)
        a, b, c = f(0, z0, depth), f(d, z0, depth), f(d / 2, z1, depth)
        A, B, C = f(0, z0, 0), f(d, z0, 0), f(d / 2, z1, 0)
        self.face([a, b, c], col); self.face([A, a, c, C], roof or col); self.face([b, B, C, c], roof or col); self.face([A, B, b, a], col)
        k = 0.8
        self.face([f(d * (1 - k) / 2, z0 + (z1 - z0) * 0.1, depth + OFF), f(d * (1 + k) / 2, z0 + (z1 - z0) * 0.1, depth + OFF), f(d / 2, z0 + (z1 - z0) * (0.1 + k), depth + OFF)], field)

    def framed(self, tri, w, glass, steel, edges=(0, 1, 2), off=0.35):
        """A triangle of glass with a steel strip along its edges (each neighbour draws its own half), the steel standing off it. Points run
        anticlockwise seen from outside."""
        P = [np.array(p, float) for p in tri]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
        self.face(tri, glass)
        L = [np.linalg.norm(P[(k + 1) % 3] - P[k]) for k in range(3)]; area = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2
        c = (P[0] * L[1] + P[1] * L[2] + P[2] * L[0]) / sum(L); t = min(0.9, w / (2 * area / sum(L)))        # (towards the middle of the inscribed circle)
        Q = [p + (c - p) * t for p in P]; o = n * off
        for k in edges: self.face([tuple(q + o) for q in (P[k], P[(k + 1) % 3], Q[(k + 1) % 3], Q[k])], steel)

    # -- out
    def best(self, side, about=(0, 0), wide=0, pitch=0):
        """How the game first shows it: seen from the direction side (u, v), centred about (u, v), framed wide metres across (0: all of it),
        from pitch degrees off straight down (0: as the rest; a low building shows its front from about 65)."""
        t = lambda p: (p[0] * self.c - p[1] * self.s, p[0] * self.s + p[1] * self.c)
        (x, y), (e, n) = t(about), t(side)
        self.look = [round(x + self.at[0], 1), round(y + self.at[1], 1), round(math.degrees(math.atan2(-e, -n)) % 360), wide, pitch]

    def skirt(self, depth=14.0, col=(150, 146, 138)):
        """Foundations: the walls carried down below the ground, for a model that stands on sloping terrain."""
        g = unary_union([Polygon(r).buffer(0.05) for r in self.foot]).simplify(0.2)
        for q in getattr(g, 'geoms', [g]):
            r = ccw(list(q.exterior.coords)[:-1]); self.loft(r, -depth, r, 0, col)

    def pack(self):
        assert len(self.v) < 65536, f'{self.n}: {len(self.v)} corners do not fit a 16-bit index'
        V = np.array(self.v, np.int16)
        g = unary_union([Polygon(r).buffer(0.6) for r in self.foot]).buffer(-0.6)
        if g.geom_type != 'Polygon': g = g.buffer(6).buffer(-6)
        if g.geom_type != 'Polygon': g = g.convex_hull
        fp = [(self.at[0] + u * self.c - v * self.s, self.at[1] + u * self.s + v * self.c) for u, v in list(g.exterior.simplify(1).coords)[:-1]]
        b64 = lambda a: base64.b64encode(a.tobytes()).decode()
        return {'n': self.n, 'lon': self.lon, 'lat': self.lat, 'h': round(float(V[:, 2].max()) / 10, 1), 'tris': len(self.tri),
                'fp': [int(round(c * 10)) for p in fp for c in p], 'src': 'model', **({'look': self.look} if self.look else {}),
                'p': b64(V.reshape(-1)), 'c': b64(np.array(self.cols, np.uint8).reshape(-1)), 'i': b64(np.array(self.tri, np.uint16).reshape(-1))}
