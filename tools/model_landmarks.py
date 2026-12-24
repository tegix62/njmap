#!/usr/bin/env python3
"""Landmarks modelled by hand: Manhattan ones into data/landmark-meshes.json, New Jersey ones into data/nj-landmark-meshes.json,
quiz towers into data/tower-meshes.json.

  python3 tools/model_landmarks.py [name ...]      (all of them without names)

Not drawn from memory: the footprint is the building's own (city data / Overture), the heights and roof lines are read off aerial LiDAR
height maps (tools/lidar_heightmap.py), and the facade is set out from its photograph (img/landmarks). The LiDAR is used as a tape measure
and not as the shape: tracing its points gave lumps. Window counts and ornament are simplified.
"""
import json, math, os, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
from modelkit import Model, rect, disc, chamfer, squircle, ccw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NYC, NJ, TOW = {}, {}, {}
def tower(n, lon, lat, ang=0.0): return lambda f: TOW.__setitem__(n, (f, lon, lat, ang, (0, 0))) or f
def nyc(n, lon, lat, ang=0.0, at=(0, 0)): return lambda f: NYC.__setitem__(n, (f, lon, lat, ang, at)) or f
def nj(n, lon, lat, ang=0.0): return lambda f: NJ.__setitem__(n, (f, lon, lat, ang, (0, 0))) or f

DARK, GLASS, PANE = (58, 64, 72), (112, 150, 156), (88, 100, 112)
LIME, LIME2 = (232, 224, 206), (212, 203, 184)
COPPER, SLATE, GOLD, WHITE = (128, 178, 158), (112, 118, 126), (240, 190, 70), (246, 245, 240)
GRASS = (104, 160, 84)


# ------------------------------------------------------------------ Manhattan's towers
@tower('Hearst Tower', -73.983532, 40.766533, -29)                                                           # u runs to Eighth Avenue (u = 24), v north to 57th Street
def hearst(m):
    # The diagrid is the building: a 40 ft module, nodes every four floors, four bays by three. On every other level the corners are cut back
    # half a bay, so between them the corner leans in, comes to a point, and leans out again. One ring of 14 nodes a level.
    gl, st, stone, sh, win = (54, 88, 100), (216, 220, 222), (222, 208, 178), (202, 186, 154), (92, 100, 108)
    u0, v0, M, dz, top = -35.6, -19.2, 12.2, 16.3, 181.7
    U, V = u0 + 4 * M, v0 + 3 * M; h = M / 2
    sharp = [(u0 + k * M, v0) for k in range(4)] + [(U, v0 + k * M) for k in range(3)] + [(U - k * M, V) for k in range(4)] + [(u0, V - k * M) for k in range(3)]
    cut = [(u0 + h + k * M, v0) for k in range(4)] + [(U, v0 + h + k * M) for k in range(3)] + [(U - h - k * M, V) for k in range(4)] + [(u0, V - h - k * M) for k in range(3)]
    for k in range(9):                                                                                       # k = 0 is the top level, cut
        z1, z0 = top - k * dz, top - (k + 1) * dz; hi, lo = (cut, sharp) if k % 2 == 0 else (sharp, cut)
        for i in range(14):
            j = (i + 1) % 14
            if k % 2 == 0:                                                                                   # cut[i] stands between sharp[i] and sharp[i + 1]
                m.framed([(*lo[i], z0), (*lo[j], z0), (*hi[i], z1)], 0.75, gl, st); m.framed([(*hi[i], z1), (*lo[j], z0), (*hi[j], z1)], 0.75, gl, st)
            else:
                m.framed([(*lo[i], z0), (*hi[j], z1), (*hi[i], z1)], 0.75, gl, st); m.framed([(*lo[i], z0), (*lo[j], z0), (*hi[j], z1)], 0.75, gl, st)
    zb = top - 9 * dz                                                                                        # the tenth floor: under it the tower stands on its big columns over the glazed lobby
    r = ccw(cut); m.cap(r, 175, (150, 156, 160)); m.loft(r, 175, r, top, (176, 182, 186))
    for a in ((-33, -12.5, -8, 6), (-8, -1, -5, 13)): m.box(*a, 175, 182, (186, 190, 192), (164, 168, 170))
    m.cap(ccw(sharp), zb, (150, 156, 160)); m.box(u0 + 1.6, U - 1.6, v0 + 1.6, V - 1.6, 22, zb, gl)
    for p in sharp: m.box(p[0] - 0.8, p[0] + 0.8, p[1] - 0.8, p[1] + 0.8, 22, zb, st)
    # the base of 1928: six floors of cast stone round the whole lot, cut corners, fluted pylons over the entrance and at the corners
    b = ccw([(-37, -31.6), (18.5, -31.6), (24, -26), (24, 24.4), (18.5, 30), (-37, 30)])
    m.foot.append(b); m.loft(b, 0, b, 20.6, stone); m.parapet(b, 20.6, 1.8, 1.2, stone, (178, 176, 168))
    m.cornice(b, 5.6, 0.7, 0.5, sh); m.cornice(b, 17.2, 0.8, 0.7, sh)
    g = [(-36, -28), (20, -28), (20, 26.5), (-36, 26.5)]; i2 = ccw([(u0 + 1, v0 + 1), (U - 1, v0 + 1), (U - 1, V - 1), (u0 + 1, V - 1)]); m.loft(ccw(g), 21.2, i2, 23.4, gl)    # the skylight between the old walls and the tower
    m.allround(b, (6.8, 10.3, 13.8), 1.7, 2.4, 3.0, win, margin=3); m.allround(b, (0.6,), 3.4, 4.2, 5.2, win, margin=3); m.allround(b, (18.4,), 1.5, 1.5, 3.0, win, margin=3)
    def pylon(p, q, s):
        d, f = m._on(p, q)
        for ds in (-1.3, 1.3):
            c = f(s + ds, 0, 0.9)[:2]; m.rev(*c, [(0.95, 5.6, stone), (0.85, 22, stone), (1.15, 22, stone), (1.15, 23, stone), (0.7, 23, stone), (0.9, 25.6, stone), (0.2, 27, stone)], 8)
    for p, q in zip(b, b[1:] + b[:1]):
        d = math.dist(p, q)
        if d < 9: pylon(p, q, d / 2); m.arch(p, q, d / 2, 2.6, 0.4, 5.2, win, 0.45)
        elif d > 45 and p[0] + q[0] > -40: [pylon(p, q, d * f) for f in ((0.4, 0.6) if abs(p[0] - q[0]) < 1 else (0.5,))]
    m.arch((24, -26), (24, 24.4), 25.2, 6.4, 0.4, 13.6, win, 0.5)                                             # the tall entrance arch on Eighth Avenue
    m.best((1, -0.55), (-6, 0), 0, 60)


@tower('Seagram Building', -73.971975, 40.758387, -29)                                                       # Park Avenue is at u = -60, v runs north to 53rd Street
def seagram(m):
    bz, gl, pink, marble, water = (62, 50, 41), (84, 62, 44), (206, 192, 180), (92, 112, 98), (112, 150, 160)
    B, P = 8.46, 0.9; u0, u1, v0, v1 = -33.0, -33.0 + 3 * 8.46, -21.8, -21.8 + 5 * 8.46; Z = 157.3 + P
    m.box(-60, 28.5, -31, 30, 0, P, pink); [m.box(-60 - k * 0.8, -59.9, -15, 14, 0, P * (3 - k) / 4, pink) for k in (1, 2)]     # the pink granite plaza, a few steps up from the avenue
    for s in (-1, 1):                                                                                        # a pool either side, and the long green marble benches
        a, b = sorted((s * 27.6 - 0.5, s * 11.5 - 0.5)); m.box(-56, -41, a, b, P, P + 0.35, pink); m.cap(rect(-55.4, -41.6, a + 0.6, b - 0.6), P + 0.65, water)
        [m.box(-50 + k * 2.4 - 0.15, -50 + k * 2.4 + 0.15, (a + b) / 2 - 0.15, (a + b) / 2 + 0.15, P + 0.65, P + 3, (226, 236, 240)) for k in range(3)]
        m.box(-58, -14, s * 30 - 1.3, s * 30 + 0.3, P, P + 1.3, marble)
    lob = P + 7.4                                                                                            # the tower stands on its columns: the lobby glass is a bay back
    for a in range(4):
        for b in range(6):
            if a in (0, 3) or b in (0, 5) or a == 1: m.box(u0 + a * B - 0.6 + (0.7 if a == 0 else -0.7 if a == 3 else 0), u0 + a * B + 0.6 + (0.7 if a == 0 else -0.7 if a == 3 else 0), v0 + b * B - 0.6 + (0.7 if b == 0 else -0.7 if b == 5 else 0), v0 + b * B + 0.6 + (0.7 if b == 0 else -0.7 if b == 5 else 0), P, lob, bz)
    m.box(u0 + B + 0.8, u1 - 0.6, v0 + 2.4, v1 - 2.4, P, lob, (150, 132, 100))                                 # (travertine lift halls glow through the clear glass)
    body = rect(u0, u1, v0, v1); spine = [(u1 - 0.5, v0 + B), (3.0, v0 + B), (3.0, v1 - B), (u1 - 0.5, v1 - B)]
    for ring, roof in ((body, Z), (spine, Z)):
        r = ccw(ring); m.cap(r, lob, bz); m.loft(r, lob, r, Z - 11.4, gl)
        m.loft(r, Z - 11.4, r, Z, (52, 44, 38)); m.parapet(r, Z - 1.2, 1.2, 0.6, (52, 44, 38), (120, 112, 104))      # the louvred plant floors, a dark band under the roof line
        for p, q in zip(r, r[1:] + r[:1]):
            d, f = m._on(p, q); n = round(d / 1.41)
            for k in range(n + 1):                                                                           # the bronze I-beams, one to every window, up the whole height
                s = d * k / n; a, b, c, e = f(s - 0.09, 0, 0)[:2], f(s - 0.09, 0, 0.34)[:2], f(s + 0.09, 0, 0.34)[:2], f(s + 0.09, 0, 0)[:2]
                for g, h in ((a, b), (b, c), (c, e)): m.face([(*g, lob - 0.6), (*h, lob - 0.6), (*h, Z), (*g, Z)], bz)
            m.cornice(ring, lob - 0.7, 0.7, 0.36, bz) if p == r[0] else None
    m.box(-28, -8, -14, 12, Z - 1.2, Z + 0.4, (112, 104, 96)); m.box(3, 28.4, v0 + B, v1 - B, 0, 41.2 + P, gl, (128, 120, 110))      # the ten floors behind, and their two low wings
    for a, b in ((-31, v0 + B), (v1 - B, 30)): m.box(3, 28.4, a, b, 0, 19.3 + P, gl, (140, 132, 122))
    m.box(-40, u0 + B, -4.4, 3.4, P + 4.2, P + 4.6, bz)                                                      # the canopy
    m.best((-1, 0.5), (-14, 0), 0, 60)


# ------------------------------------------------------------------ Manhattan
@nyc('Javits Center', -74.002357, 40.757776, -28.8)
def javits(m):
    # The roof is read from above: heights and reflectivity off the LiDAR (every step flat to its edge, at 21, 31, 40 and 55 m), its colours off
    # Sentinel-2 passes of 2023-25: a sedum field, a white membrane round it with rows of air handlers, dark glass on the palace.
    # (The extension of 2021 to the north is another building and is not modelled.)
    g, pale, white, unit, path = (52, 112, 98), (204, 208, 206), (232, 228, 216), (188, 192, 192), (150, 152, 138)
    dark, sed = (50, 54, 65), (92, 132, 66)
    R = lambda *a: Polygon(rect(*a)); U = lambda *a: unary_union([R(*q) for q in a])
    m.slab(Polygon([(-111, -152), (85, -152), (85, 153), (-57, 153), (-57, 126), (-111, 126)]), 0, 21, g, white, 1.2, corner=2)
    def green(ring, z): m.cap(ccw(ring), z + 0.3, sed)
    green([(-81, -23), (24, -23), (26, -6), (36, 2), (36, 149), (-53, 149), (-53, 122), (-81, 122)], 21)
    green([(-81, -149), (33, -149), (33, -106), (24, -100), (22, -88), (-81, -88)], 21)
    green(rect(55, 82, 18, 149), 21); green(rect(55, 81, -149, -129), 21); green(rect(-79, 23, -67, -43), 31); green(rect(-108, -84, -36, -16), 31); green(rect(-108, -84, -94, -74), 31)
    for a in ((-19.5, -18.7, -23, 149), (-81, 36, 69.6, 70.6)): m.cap(rect(*a), 21.6, path)
    def ahu(u, v, w, d, h, z=21): m.box(u - w / 2, u + w / 2, v - d / 2, v + d / 2, z, z + h, unit, (214, 216, 214))
    for u in (-68, -41, -14, 14):
        for v in (138, 111, 83, 56, 28, 0.5, -110, -131):
            if not (v == 138 and u == -68): ahu(u, v, 10, 3.6, 2.4)
    for v in (117, 110.5, 105, 99.5, 90, 83.5, 78, 62, 56, 50.5, 44, 34.5, 28, 22, 16, 7, 0.5, -5.5, -103, -108.5, -114.5, -120, -130.5, -137, -142.5): ahu(-94, v, 13, 3.4, 3.4)
    for v0 in (138, 111, 83, 56, 28, 1, -108, -137): [ahu(43, v0 + d, 10, 3, 2.8) for d in (0, -7)]
    for v in (-27, -35, -75, -82): [ahu(u, v, 11, 3, 2.8) for u in (-67, -52, -38, -24, -9, 4)]
    for *q, h in ((25.5, 111, -97.5, -12.5, 31), (54, 84.5, -125, 15, 31), (-82, 27, -70, -40, 31), (-111.6, -80, -97, -12, 31), (25.5, 111, -70, -40, 40.5), (54, 84.5, -97.5, -12.5, 40.5), (-111.6, -80, -70, -40, 40.5), (54, 84.5, -70, -40, 55)):
        m.slab(R(*q), 0, h, g, white, 1.8, corner=1.6)
    U, V = (25.5, 54, 84.5, 111), (-125, -97.5, -70, -40, -12.5, 15)
    for a in range(3):                                                                                       # each bay of the palace has a very shallow pyramid of dark glass for a roof
        for b in range(5):
            if a != 1 and b in (0, 4): continue
            h = (31, 40.5, 55)[(a == 1) + (b == 2)] if b not in (0, 4) else 31
            e = 1.9; r = ccw(rect(U[a] + e, U[a + 1] - e, V[b] + e, V[b + 1] - e)); c = ((U[a] + U[a + 1]) / 2, (V[b] + V[b + 1]) / 2, h + 1.7)
            for p, q in zip(r, r[1:] + r[:1]): m.face([(*p, h + 0.15), (*q, h + 0.15), c], dark)
    r = ccw(rect(-109.7, -81.9, -68.1, -41.9))
    for p, q in zip(r, r[1:] + r[:1]): m.face([(*p, 40.65), (*q, 40.65), (-95.8, -55, 42.2)], dark)
    m.box(110, 124, -72, -38, 6, 6.9, pale); [m.box(122, 122.6, v, v + 0.6, 0, 6, pale) for v in (-71, -63, -55, -47, -39)]    # the canopy on Eleventh Avenue
    m.best((1, 0.75), (66, -40), 175, 66)
    m.box(84.6, 86.4, -150, -100, 4.4, 5.2, pale); m.box(84.6, 86.4, 18, 150, 4.4, 5.2, pale)


@nyc('Stock Exchange', -74.011255, 40.706925, 63.4, (9, -28))                                              # u runs along Broad Street, the street is at v < 0
def exchange(m):
    st, sh = (240, 234, 220), (206, 199, 182)
    m.prism([m.uv(*p) for p in [(27, 8), (9, -28), (-10, -18), (-7, -14), (-28, -4), (-12, 28)]], 0, 41, st, (176, 172, 164))
    W = ((0, 0), (40, 0))
    m.box(1, 39, -1.6, 0, 0, 10.5, st); m.cornice(rect(1, 39, -1.6, 0.4), 10.5, 0.8, 0.6, sh)                 # the rusticated base, seven doors and seven windows
    B = ((1, -1.6), (39, -1.6))
    for k in range(7): m.panel(*B, 4 + k * 4.55, 6.7 + k * 4.55, 0.5, 4.6, DARK); m.arch(*B, 5.35 + k * 4.55, 2.4, 6, 9.6, DARK)
    m.panel(*W, 5.2, 34.8, 12, 28.6, (72, 92, 102), 0.35)                                                    # the great window behind the columns
    for z in (16, 20, 24): m.panel(*W, 5.2, 34.8, z, z + 0.5, (150, 160, 160), 0.6)
    for k in range(6): m.column(7.6 + k * 4.96, -1.7, 1.15, 11.3, 28.4, st, 10)
    for u in (3, 37): m.box(u - 1.9, u + 1.9, -2.2, 0, 11.3, 28.4, st)
    m.box(0.6, 39.4, -3, 0, 28.4, 31.4, st); m.cornice(rect(0.6, 39.4, -3, 0.2), 31.4, 0.6, 0.6, sh)
    m.pediment((0.2, 0), (39.8, 0), 32, 38.6, 3.4, st, (196, 188, 170), sh)
    m.cornice([m.uv(*p) for p in [(27, 8), (9, -28), (-10, -18), (-7, -14), (-28, -4), (-12, 28)]], 39.6, 1.4, 0.7, sh)
    m.box(4, 36, 6, 34, 41, 45, st, (176, 172, 164))
    N = [m.uv(-28, -4), m.uv(-12, 28)][::-1]                                                                # the New Street side has its own row of columns
    m.panel(N[0], N[1], 5, 31, 12, 28, (72, 92, 102))


@nyc('Federal Hall', -74.010248, 40.707327, 53.7, (-16.5, -21.5))                                           # u runs in from Wall Street, the steps are at u = 0
def federal(m):
    st, sh, rf = (234, 230, 220), (204, 199, 188), (150, 156, 158)
    L, W = 56, 14.2
    for k in range(6): m.box(0.9 * k, 7, -W, W, 0.6 * k, 0.6 * (k + 1), sh)                                    # the steps up from Wall Street, between their two cheek walls
    for s in (-1, 1): m.box(0, 7, *sorted((s * W, s * (W - 1.6))), 0, 4, st)
    m.box(7, L, -W, W, 0, 3.6, st)
    m.box(11.5, L - 4, -W + 1, W - 1, 3.6, 13.6, st)                                                          # the cella, and the eight Doric columns of each front
    for k in range(8):
        v = -W + 1.3 + k * (2 * W - 2.6) / 7
        m.column(7.6, v, 0.95, 3.6, 13.6, st, 10); m.column(L - 1.2, v, 0.95, 3.6, 13.6, st, 10)
    m.box(6.4, L, -W, W, 13.6, 16, st); m.cornice(rect(6.4, L, -W, W), 16, 0.5, 0.5, sh)
    m.gable(6, L + 0.4, -W - 0.4, W + 0.4, 16.5, 21, rf, st, eave=0.3)
    for p, q in (((6, W), (6, -W)), ((L + 0.4, -W), (L + 0.4, W))): m.pediment(p, q, 16.6, 20.7, 0.1, st, sh, rf)
    for p, q in (((11.5, -W + 1), (L - 4, -W + 1)), ((L - 4, W - 1), (11.5, W - 1))):
        m.windows(p, q, (5, 9.6), 1.7, 3, 4.4, DARK)
    for k in range(9):                                                                                     # pilasters along the sides
        u = 11.5 + k * 4.95
        for s in (-1, 1): m.box(u - 0.5, u + 0.5, *sorted((s * (W - 1), s * W)), 3.6, 13.6, st)
    m.arch((11.5, W - 1), (11.5, -W + 1), 13.2, 2.8, 3.8, 9.5, DARK)
    m.box(1.4, 4.2, -1.5, 1.5, 1.8, 5, sh); m.rev(2.8, 0, [(0.9, 5, (98, 112, 98)), (0.7, 7.4, (98, 112, 98)), (0.35, 8, (98, 112, 98)), (0.35, 8.7, (98, 112, 98))], 8)     # Washington, in bronze


@nyc('Radio City Music Hall', -73.979836, 40.760054, -29.2)
def radio(m):
    st, rf, win = (222, 210, 188), (168, 160, 146), (120, 112, 104)
    P = lambda *a: [m.uv(*p) for p in a]
    hall = P((28, 12), (4, -31), (65, -66), (90, -21))
    m.prism(P((64, -70), (93, -17), (32, 17), (2, -36)), 0, 30, st, rf)                                    # the auditorium runs back along 50th Street
    a = m.prism(hall, 30, 35, st, rf)
    S = P((2, -36), (64, -70))
    for k in range(3): m.disc_on(*S, 24 + k * 13, 21, 2.7, (196, 150, 74)); m.disc_on(*S, 24 + k * 13, 21, 1.7, (92, 128, 134), 0.5)     # the three plaques: dance, drama, song
    office = P((31, 18), (1, -35), (-32, -17), (-2, 36))
    m.prism(office, 0, 26, st, rf)                                                                            # the front of it is the foot of 1270 Sixth Avenue
    m.prism(P((-5, 25), (-7, 26), (-26, -8), (-24, -9)), 26, 30, st, rf)
    t1 = m.prism(P((1, 23), (22, 11), (25, 15), (3, 27)), 26, 110, st, rf); t2 = m.prism(P((-21, -17), (0, -29), (2, -25), (-19, -13)), 26, 110, st, rf)
    t3 = m.prism(P((-5, 25), (-24, -9), (2, -25), (22, 11)), 26, 116.7, st, rf); m.prism(P((-3, 17), (-16, -7), (0, -17), (13, 8)), 116.7, 124.7, st, rf)
    for r in (t1, t2, t3):                                                                                 # tall strips of windows between the piers
        for p, q in zip(r, r[1:] + r[:1]):
            if math.dist(p, q) > 8: m.windows(p, q, (28,), 1.5, (80 if r is not t3 else 86), 3.1, win, 1)
    m.allround(office, (9,), 1.5, 15, 3.4, win, margin=2)
    blue, red, neon = (64, 92, 160), (226, 74, 58), (250, 220, 150)                                           # the marquee wraps the corner of 50th Street
    sw, nw, se = P((-32, -17), (-2, 36), (1, -35))
    m.box(sw[0] - 3.5, sw[0], sw[1] - 3.5, nw[1] - 18, 4.6, 7.6, blue, (70, 70, 74)); m.box(sw[0] - 3.5, se[0] + 14, sw[1] - 3.5, sw[1], 4.6, 7.6, blue, (70, 70, 74))
    for p, q in (((sw[0] - 3.5, nw[1] - 18), (sw[0] - 3.5, sw[1] - 3.5)), ((sw[0] - 3.5, sw[1] - 3.5), (se[0] + 14, sw[1] - 3.5))):
        d = math.dist(p, q); m.panel(p, q, 1, d - 1, 5.3, 6.9, neon); m.panel(p, q, 0, d, 4.6, 5, red); m.panel(p, q, 0, d, 7.2, 7.6, red)
    for u0, v0, w, d in ((sw[0] - 2.4, sw[1] + 5, 2.4, 1.2), (sw[0] + 5, sw[1] - 2.4, 1.2, 2.4), (sw[0] - 2.4, nw[1] - 21, 2.4, 1.2)):                 # the tall RADIO CITY signs
        m.box(u0, u0 + w, v0, v0 + d, 8, 29, (190, 204, 210)); r = rect(u0, u0 + w, v0, v0 + d)
        for p, q in zip(r, r[1:] + r[:1]):
            L = math.dist(p, q)
            if L > 2:
                for k in range(9): m.panel(p, q, 0.5, L - 0.5, 9.2 + k * 2.1, 10.7 + k * 2.1, red)


@nyc('Guggenheim', -73.95889, 40.782995, -28.3)
def guggenheim(m):
    w, w2, gap = (250, 246, 236), (232, 226, 214), (98, 100, 104)
    P = lambda *a: [m.uv(*p) for p in a]
    base = P((8, -25), (5, -23), (-1, -33), (-17, -23), (-27, -13), (-27, -7), (-22, 2), (-13, 9), (2, 36), (17, 27), (6, 1), (14, -6), (18, -8))
    m.prism(base, 0, 4.2, gap, w); m.cornice(base, 4.2, 3.4, 1.2, w); m.cap(base, 7.6, w)                      # the long low band the spiral stands on
    cu, cv = m.uv(-5, -8.5); z, r = 7.6, 15.2
    for k in range(4):                                                                                     # four turns of the ramp, each wider than the one below, a dark slot between
        m.rev(cu, cv, [(r, z, gap), (r, z + 1.8, w2), (r + 0.9, z + 1.8, w), (r + 1.7, z + 4.9 + 0.35 * k, w), (r, z + 4.9 + 0.35 * k, w)], 40)
        z += 4.9 + 0.35 * k; r += 1.25
    m.rev(cu, cv, [(r - 0.6, z, w2), (r - 0.6, z - 0.6, w2), (11, z - 0.6, w2)], 40)
    m.dome(cu, cv, 10.5, z - 0.6, 3.4, (150, 178, 190), 12, 4)                                              # the skylight, with its twelve ribs
    for k in range(12):
        a = 2 * math.pi * k / 12; c, s = math.cos(a), math.sin(a); n = (-s * 0.25, c * 0.25)
        for (r0, z0), (r1, z1) in zip([(10.8, z - 0.5), (9.9, z + 1.0), (7.6, z + 2.1), (4.2, z + 2.9)], [(9.9, z + 1.0), (7.6, z + 2.1), (4.2, z + 2.9), (0.5, z + 3.2)]):
            m.face([(cu + r0 * c + n[0], cv + r0 * s + n[1], z0), (cu + r0 * c - n[0], cv + r0 * s - n[1], z0), (cu + r1 * c - n[0], cv + r1 * s - n[1], z1), (cu + r1 * c + n[0], cv + r1 * s + n[1], z1)], w)
    mu, mv = m.uv(2, 22)                                                                                   # the Monitor, the small round building at 89th Street
    m.rev(mu, mv, [(7.4, 7.6, gap), (7.4, 8.6, w), (8, 8.6, w), (8, 12.6, w), (7, 12.6, gap), (7, 13.4, w), (7.6, 13.4, w), (7.6, 18, w)], 28)
    m.prism(P((6, 30), (14, 26), (6, 10), (-2, 14)), 7.6, 16.5, w)
    t = m.prism(P((6, 1), (17, 27), (28, 21), (14, -6)), 0, 41, (226, 216, 196), (190, 184, 172))               # the limestone annex behind it (1992), a plain grid
    for p, q in zip(t, t[1:] + t[:1]):
        L = math.dist(p, q)
        for k in range(1, 9): m.panel(p, q, 0.2, L - 0.2, k * 4.55, k * 4.55 + 0.35, (186, 176, 158))
        for k in range(1, int(L // 4.6)): m.panel(p, q, k * 4.6, k * 4.6 + 0.35, 1, 40.5, (186, 176, 158))


@nyc('United Nations', -73.968099, 40.748919, 61.1)                                                         # u runs north along the river, v to First Avenue
def un(m):
    mb, gl, rf = (238, 236, 228), (96, 150, 146), (186, 190, 186)
    P = lambda *a: [m.uv(*p) for p in a]
    s = P((30, 33), (-12, -42), (-30, -32), (12, 43)); u0, u1 = min(p[0] for p in s), max(p[0] for p in s); v0, v1 = min(p[1] for p in s), max(p[1] for p in s)
    m.box(u0, u1, v0, v1, 0, 154, mb, rf); m.box(u0 + 22, u1 - 22, v0 + 4, v1 - 4, 154, 160, rf)                 # the Secretariat: glass on the two long sides, blank marble ends
    for p, q in (((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))):
        L = math.dist(p, q); z = 6
        for top in (22, 56, 98, 146):                                                                      # four blocks of glass between the dark bands of the machine floors
            m.panel(p, q, 1, L - 1, z, top, gl); z = top + 3.4; m.panel(p, q, 1, L - 1, top, z, (74, 96, 98))
        for k in range(1, 38): m.panel(p, q, 1, L - 1, 6 + 3.75 * k, 6.5 + 3.75 * k, (142, 184, 178), 0.5)
        for k in range(1, 9): m.panel(p, q, k * L / 9, k * L / 9 + 0.5, 6, 146, (142, 184, 178), 0.55)
    ga = P((47, 63), (29, 73), (24, 66), (-19, 89), (9, 140), (30, 194), (18, 201), (32, 233), (118, 185), (115, 181), (114, 182), (72, 108))
    g = ccw(ga); us = [p[0] for p in g]; vs = [p[1] for p in g]; a0, a1 = min(us), max(us); b0, b1 = min(vs), max(vs)     # the General Assembly: sides that curve in, a roof that sags, a dome
    n = 24; C = (b0 + b1) / 2
    half = lambda t: 24 + 13 * (2 * t - 1) ** 2 + 4 * t                                                       # narrow at the waist, wide at both ends
    sag = lambda t: 15.5 + 9.5 * (2 * t - 1) ** 2
    st = [(a0 + (a1 - a0) * k / n, half(k / n), sag(k / n)) for k in range(n + 1)]
    for (x0, h0, z0), (x1, h1, z1) in zip(st, st[1:]):
        for sgn in (-1, 1): m.face([(x0, C + sgn * h0, 0), (x1, C + sgn * h1, 0), (x1, C + sgn * h1, z1), (x0, C + sgn * h0, z0)], mb)
        m.face([(x0, C - h0, z0), (x1, C - h1, z1), (x1, C + h1, z1), (x0, C + h0, z0)], rf)
    for x, h, z in (st[0], st[-1]): m.face([(x, C - h, 0), (x, C + h, 0), (x, C + h, z), (x, C - h, z)], mb)
    x, h, z = st[-1]; m.windows((x, C - h), (x, C + h), (2,), 2.4, z - 5, 3.6, (118, 152, 156), 2)
    x, h, z = st[0]; m.windows((x, C + h), (x, C - h), (2,), 2.4, z - 5, 3.6, (118, 152, 156), 2)
    m.foot.append([(x, C - h) for x, h, _ in st] + [(x, C + h) for x, h, _ in st[::-1]])
    m.rev(a0 + (a1 - a0) * 0.5, C, [(11.5, 15, mb), (11.5, 18, (150, 172, 160))], 28); m.dome(a0 + (a1 - a0) * 0.5, C, 11.2, 18, 6.5, (150, 172, 160), 28, 6)
    c = m.prism(P((111, 87), (123, 83), (49, -38), (5, -11), (47, 63), (72, 108)), 0, 17, mb, rf)              # the Conference Building, along the river
    m.allround(c, (4, 10.5), 5, 4.2, 5.6, gl, least=30)
    l = m.prism(P((-30, -32), (-12, -42), (-8, -34), (33, -56), (17, -83), (-46, -48), (-40, -37), (-53, -29), (-50, -22)), 0, 10, mb, rf); m.allround(l, (2.5,), 3.6, 5.5, 4.4, gl, least=20)    # the library


@nyc('Plaza Hotel', -73.974459, 40.76445, -28.5)                                                            # u runs east to Grand Army Plaza, v north to Central Park South
def plaza(m):
    st, sh, rf, gr, win = (240, 234, 218), (214, 206, 188), (112, 142, 130), (92, 122, 112), (118, 122, 128)
    P = lambda *a: [m.uv(*p) for p in a]
    o = P((-55, -1), (-41, 24), (-29, 18), (-15, 48), (52, 11), (22, -45)); S = min(p[1] for p in o)
    e, n = max(p[0] for p in o) - 1, max(p[1] for p in o) - 1; w = P((-55, -1))[0][0]; wn = P((-15, 48))[0][0]; mid = P((-41, 24))[0][1]
    t = [(w, S), (e, S), (e, n), (wn, n), (wn, mid), (w, mid)]
    m.prism(t, 0, 56, st, sh)
    yard = (w + 16, e - 24, S + 17, mid - 2)
    for z in (11, 44, 54.6): m.cornice(t, z, 1.2 if z > 50 else 0.7, 1.1 if z > 50 else 0.6, sh)
    rows = [13.5 + 3.35 * k for k in range(9)] + [46, 49.6]
    m.allround(t, (1.5, 6.6), 1.9, 3.2, 3.8, win, margin=2.5); m.allround(t, rows, 1.25, 1.9, 3.05, win, margin=3.6)
    def mans(u0, u1, v0, v1, i=7): m.hip(u0, u1, v0, v1, 56, 71, rf, i, gr)                                   # the green mansard, five storeys of it
    mans(e - 24, e, S, n); mans(wn, e - 14, n - 20, n); mans(w, e - 14, S, S + 19)
    if mid - S > 25: mans(w, w + 18, S, mid)
    def dormers(p, q, d0=4):
        L = math.dist(p, q); k = int((L - 2 * d0) // 5.2); g = (L - 2 * d0) / max(k, 1); _, f = m._on(p, q)
        for i in range(k):
            s = d0 + g * (i + 0.5)
            for z, back in ((57.5, 0.6), (62, 2.7)):
                a, b, c, d = f(s - 1.1, z, -back), f(s + 1.1, z, -back), f(s + 1.1, z + 2.6, -back), f(s - 1.1, z + 2.6, -back); top = f(s, z + 3.7, -back)
                m.face([a, b, c, top, d], st); m.face([f(s - 0.7, z + 0.3, 0.3 - back), f(s + 0.7, z + 0.3, 0.3 - back), f(s + 0.7, z + 2.4, 0.3 - back), f(s - 0.7, z + 2.4, 0.3 - back)], win)
                m.face([d, top, f(s, z + 3.7, -back - 2.4), f(s - 1.1, z + 2.6, -back - 2)], gr); m.face([c, top, f(s, z + 3.7, -back - 2.4), f(s + 1.1, z + 2.6, -back - 2)], gr)
    dormers((w, S), (e, S), 8); dormers((e, S), (e, n), 14); dormers((e, n), (wn, n), 12)
    def big(p, q, s, wd=11):                                                                                # the big gables that stand up from the cornice
        d, f = m._on(p, q); z0, z1, z2 = 55.8, 64, 73
        for off in (0.4,): m.face([f(s - wd / 2, z0, off), f(s + wd / 2, z0, off), f(s + wd / 2, z1, off), f(s, z2, off), f(s - wd / 2, z1, off)], st)
        for sg in (-1, 1):
            m.face([f(s + sg * wd / 2, z0, 0.4), f(s + sg * wd / 2, z1, 0.4), f(s + sg * wd / 2, z1, -4), f(s + sg * wd / 2, z0, -1)], st)
            m.face([f(s + sg * wd / 2, z1, 0.4), f(s, z2, 0.4), f(s, 70.8, -7), f(s + sg * wd / 2, z1, -4)], rf)
        for z, c in ((57.5, 3), (61.8, 3), (66, 1)):
            for i in range(c): m.panel(p, q, s + (i - (c - 1) / 2) * 3 - 0.65, s + (i - (c - 1) / 2) * 3 + 0.65, z, z + 2.6, win, 0.7)
        m.spire(*f(s, 0, 0)[:2], 0.5, 73, 77, gr)
    H = n - S
    big((e, S), (e, n), 13); big((e, S), (e, n), H - 13); big((e, n), (wn, n), 12); big((w, S), (e, S), e - w - 12); big((e, n), (wn, n), e - wn - 9, 9)
    for u, v in ((e, n), (e, S), (wn, n)):                                                                    # round turrets on the corners
        m.rev(u - 0.6, v + (-0.6 if v > S else 0.6), [(0.4, 8.5, sh), (2.6, 11.5, st), (2.6, 60, sh), (3, 60, sh), (3, 61, gr), (2.6, 61, gr), (1.7, 65.5, gr), (0.4, 68.5, gr), (0, 71, gr)], 12)
    m.box(e, e + 4, (S + n) / 2 - 7, (S + n) / 2 + 7, 0, 5, st, gr)


# ------------------------------------------------------------------ New Jersey
def lighthouse(m, r0, r1, z1, top, bands, lantern, n=24, base=None, turn=0.0):
    """bands: [(fraction of the shaft, colour up to there), ...]"""
    if base: m.rev(0, 0, [(base[0], 0, base[2]), (base[0], base[1], base[2]), (r0, base[1], base[2])], n, turn)
    z0 = base[1] if base else 0; f0 = 0; R = lambda f: r0 + (r1 - r0) * f ** 0.85                             # a slight outward curve to the foot
    for f1, col in bands:
        k = max(2, round((f1 - f0) * 10)); fs = [f0 + (f1 - f0) * i / k for i in range(k + 1)]
        for a, b in zip(fs, fs[1:]): m.loft(disc(0, 0, R(a), n, turn), z0 + (z1 - z0) * a, disc(0, 0, R(b), n, turn), z0 + (z1 - z0) * b, col)
        f0 = f1
    if not base: m.foot.append(disc(0, 0, r0, n, turn))
    body, dk = lantern; h = top - z1
    m.rev(0, 0, [(r1, z1, body), (r1 + 1.1, z1 + h * 0.1, body), (r1 + 1.1, z1 + h * 0.16, dk), (r1 * 0.86, z1 + h * 0.16, body), (r1 * 0.86, z1 + h * 0.42, body), (r1 + 0.6, z1 + h * 0.42, dk), (r1 + 0.6, z1 + h * 0.46, dk), (1.75, z1 + h * 0.46, (190, 214, 220)), (1.75, z1 + h * 0.76, body)], n, turn)
    m.rev(0, 0, [(2.15, z1 + h * 0.76, body), (1.5, z1 + h * 0.86, body), (0.4, z1 + h * 0.92, body), (0.4, z1 + h * 0.96, body), (0, top, body)], n, turn)
    for r, z in ((r1 + 1.05, z1 + h * 0.16), (r1 + 0.55, z1 + h * 0.46)):                                      # the railings
        m.loft(disc(0, 0, r, n, turn), z + 0.9, disc(0, 0, r, n, turn), z + 1.15, dk)
        for k in range(0, n, 2): a = 2 * math.pi * (k + turn) / n; m.box(r * math.cos(a) - 0.06, r * math.cos(a) + 0.06, r * math.sin(a) - 0.06, r * math.sin(a) + 0.06, z, z + 0.9, dk, False) if z > 1 else None
    for k in range(8): a = 2 * math.pi * k / 8; m.box(1.78 * math.cos(a) - 0.1, 1.78 * math.cos(a) + 0.1, 1.78 * math.sin(a) - 0.1, 1.78 * math.sin(a) + 0.1, z1 + h * 0.46, z1 + h * 0.76, body, False)
    for k, f in enumerate((0.12, 0.34, 0.56, 0.78)):                                                          # windows up the stair
        a = math.pi / 2 * k + 0.5; r = R(f) + 0.12; z = z0 + (z1 - z0) * f; c, s = math.cos(a), math.sin(a)
        m.face([(r * c + 0.5 * s, r * s - 0.5 * c, z), (r * c - 0.5 * s, r * s + 0.5 * c, z), (r * c - 0.5 * s, r * s + 0.5 * c, z + 1.8), (r * c + 0.5 * s, r * s - 0.5 * c, z + 1.8)], DARK)

RED, BLK, YEL = (196, 62, 52), (56, 56, 60), (246, 226, 164)
@nj('Absecon Lighthouse', None, None)
def absecon(m): lighthouse(m, 4.12, 2.25, 45.5, 52.3, [(0.55, YEL), (0.82, BLK), (1, YEL)], (YEL, (200, 180, 120)))
@nj('Barnegat Lighthouse', None, None)
def barnegat(m): lighthouse(m, 4.3, 2.5, 45, 51.6, [(0.48, WHITE), (1, RED)], ((206, 70, 56), BLK))
@nj('Cape May Lighthouse', None, None)
def capemay(m): lighthouse(m, 4.12, 2.4, 41, 47.9, [(1, (242, 232, 206))], (RED, (150, 48, 42)), base=(5, 1.2, (214, 204, 180)))
@nj('Sandy Hook Lighthouse', None, None)
def sandyhook(m): lighthouse(m, 4.42, 2.3, 25.5, 31.4, [(1, WHITE)], (RED, (150, 48, 42)), n=8, turn=0.5)


@nj('High Point Monument', None, None, 66.2)
def highpoint(m):
    st, sh = (206, 204, 198), (178, 176, 170)
    m.box(-9, 9, -9, 9, 0, 1.2, sh); m.box(-7.4, 7.4, -7.4, 7.4, 1.2, 2.6, sh); m.box(-5.9, 5.9, -5.9, 5.9, 2.6, 11, st)
    m.cornice(rect(-5.9, 5.9, -5.9, 5.9), 11, 0.8, 0.5, sh); m.cap(rect(-5.9, 5.9, -5.9, 5.9), 11.8, sh)
    a, b = rect(-5.1, 5.1, -5.1, 5.1), rect(-3.05, 3.05, -3.05, 3.05); m.loft(a, 11.8, b, 63.5, st); m.loft(b, 63.5, rect(-0.02, 0.02, -0.02, 0.02), 68.6, sh)
    for k in range(1, 13):                                                                                  # courses of stone, and the slit windows
        f = k / 13; r = 5.1 - 2.05 * f + 0.06; z = 11.8 + 51.7 * f; q = rect(-r, r, -r, r); m.loft(q, z, q, z + 0.3, sh)
    for p, q in ((((-5.9, -5.9), (5.9, -5.9))), ((5.9, 5.9), (-5.9, 5.9))): m.arch(p, q, 5.9, 2.2, 2.6, 6.6, DARK)
    for f in (0.2, 0.45, 0.7, 0.93):
        r = 5.1 - 2.05 * f; z = 11.8 + 51.7 * f
        for p, q in (((-r, -r), (r, -r)), ((r, -r), (r, r)), ((r, r), (-r, r)), ((-r, r), (-r, -r))): m.panel(p, q, r - 0.35, r + 0.35, z, z + 2, DARK, 0.2)


@nj('MetLife Stadium', None, None, 104.7)
def metlife(m):
    al, al2, seat, seat2, roof = (206, 212, 220), (168, 176, 188), (132, 140, 152), (116, 124, 137), (178, 184, 192)
    N = 120; ring = lambda s: squircle(141 - 78 * s, 113 - 72 * s, 3.1 + 5 * s ** 1.5, N)
    sec = lambda i: (108, 114, 126) if i % 5 == 0 else seat; sec2 = lambda i: (100, 107, 120) if i % 5 == 0 else seat2
    R = ring(0); m.foot.append(R); gate = {k for c in (0, 30, 60, 90) for k in range(c - 3, c + 3)}
    m.loft(R, 0, R, 5, lambda i: (74, 80, 90) if i % 4 else al2)                                             # the open ground floor, then the aluminium louvres
    for k in range(11): m.loft(R, 5 + 3 * k, R, 8 + 3 * k, (lambda i, k=k: (98, 110, 124) if i % N in {x % N for x in gate} and k < 7 else (al if k % 2 else al2)))
    m.loft(R, 38, R, 42, (84, 90, 100))
    P = [(0, 42, roof), (6, 42, (90, 96, 106)), (6.6, 53, roof), (20, 55, (90, 96, 106)), (20.4, 41, sec), (28.5, 35, sec), (34, 23, (92, 124, 172)), (34.6, 20, sec2), (43, 17, (92, 124, 172)), (44, 13.5, sec), (53, 8.4, sec2), (73, 1.4, (70, 76, 86)), (74, 0.4, (120, 126, 120)), (77, 0.4, None)]
    for (d0, z0, c), (d1, z1, _) in zip(P, P[1:]): m.loft(ring(d0 / 77), z0, ring(d1 / 77), z1, c)
    m.cap(ring(1), 0.4, (112, 124, 112))
    m.cap(rect(-54.9, 54.9, -24.4, 24.4), 0.7, GRASS)
    for s in (-1, 1): m.cap(rect(*sorted((s * 45.7, s * 54.9)), -24.4, 24.4), 1.0, (52, 84, 150))
    for k in range(-5, 6): m.cap(rect(k * 9.14 - 0.35, k * 9.14 + 0.35, -24.4, 24.4), 1.3, WHITE)
    for v in (-24.8, 24.8): m.cap(rect(-55, 55, v - 0.4, v + 0.4), 1.3, WHITE)
    for su in (-1, 1):                                                                                     # the four corner video boards
        for sv in (-1, 1):
            c, s = math.cos(math.radians(45)), math.sin(math.radians(45)); u, v = su * 95, sv * 78; a = (u - su * 13 * c, v + sv * 13 * s); b = (u + su * 13 * c, v - sv * 13 * s)
            p, q = (a, b) if su * sv < 0 else (b, a)
            for off, col in ((0, (60, 64, 72)), (-0.6, (72, 150, 214)), (0.6, (72, 150, 214))): m.panel(p, q, 0 if off == 0 else 1, 26 if off == 0 else 25, 42 if off == 0 else 43, 55 if off == 0 else 54, col, off)


@nj('Red Bull Arena', None, None, 92.5)
def redbull(m):
    sk, rf, N = (222, 226, 230), (236, 238, 240), 96
    ring = lambda s: squircle(102.5 - 44.5 * s, 82 - 46 * s, 3.4 + 6 * s ** 1.4, N, cv=2.5 * s)
    ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
    hump = lambda u, v: 4.5 * ease(0, 1, 1 - (u / 50) ** 2) * ease(0, 30, -v) if v < 0 else -2.5 * ease(0, 1, (75 - abs(u)) / 30) * ease(10, 35, v)    # the river stand swells up, the far one sits lower
    Z = lambda z: (lambda p: z + hump(*p))
    R = ring(0); m.foot.append(R)
    m.loft(R, 0, R, 6, lambda i: (150, 60, 62) if i % 3 == 0 else (96, 102, 110))
    m.loft(R, 6, R, 21, sk); m.loft(R, 21, ring(0.03), Z(26), sk); m.loft(ring(0.03), Z(26), ring(0.12), Z(30), rf)
    for a, b in ((0.12, 0.5), (0.5, 1)): m.loft(ring(a), Z(30 + 2 * a), ring(b), Z(30 + 2 * b), lambda i: rf if (i // 2) % 2 else (216, 222, 226))    # the roof covers every seat
    m.loft(ring(1), Z(32), ring(1), Z(30.4), (120, 126, 134)); m.loft(ring(1), Z(30.4), ring(0.2), 24, (150, 156, 164))
    seat = lambda i: (176, 58, 60) if (i // 3) % 2 else (156, 48, 52)
    m.loft(ring(0.2), 24, ring(0.62), 12, seat); m.loft(ring(0.62), 12, ring(0.63), 9, (210, 212, 214)); m.loft(ring(0.63), 9, ring(1.02), 1, seat)
    m.cap(ring(1.02), 0.4, GRASS)
    for k in range(6): m.cap(rect(-54 + 18 * k, -45 + 18 * k, -30, 35), 0.8, (122, 178, 98))
    for r in (rect(-54.4, -54, -31, 36), rect(54, 54.4, -31, 36), rect(-54, 54, -31, -30.5), rect(-54, 54, 35.5, 36), rect(-0.25, 0.25, -31, 36)): m.cap(r, 1.1, WHITE)


@nj('Prudential Center', None, None, 69.5)                                                                   # the plaza front, between the two glass drums, is at v = -74
def prudential(m):
    br, bk, gl, rf = (196, 98, 76), (84, 88, 96), (122, 168, 186), (188, 190, 192)
    m.prism([(-60, 73), (-60, -48), (-33, -48), (-33, -74), (69, -74), (69, -50), (94, -50), (94, 50), (74, 50), (74, 73)], 0, 35, (150, 152, 156), rf)
    m.box(-95, -60, -49, 50, 0, 17, br, rf); m.box(-95, -60, 50, 73, 0, 25, br, rf)
    for u in (-44, 80):
        m.rev(u, -61, [(12.4, 0, gl), (12.4, 36, (96, 102, 110))], 28)
        for z in range(5, 36, 5): m.rev(u, -61, [(12.6, z, WHITE), (12.6, z + 0.5, WHITE)], 28)
    F = ((-33, -74), (69, -74)); m.box(-33, 69, -75.2, -74, 0, 37, bk)                                         # the black frame, two brick panels, the glass wall between them
    F = ((-33, -75.2), (69, -75.2)); m.panel(*F, 3, 99, 0.5, 6, (92, 130, 146)); m.panel(*F, 5, 25, 7.5, 31, br); m.panel(*F, 77, 97, 7.5, 31, br); m.panel(*F, 27, 75, 7.5, 31, gl)
    for k in range(12): m.panel(*F, 40 + k * 2, 40.9 + k * 2, 10, 30, bk, 0.8)
    for s in (15, 87): m.disc_on(*F, s, 19, 5, WHITE, 0.8, 24); m.disc_on(*F, s, 19, 3.7, br, 1.1, 24)
    m.panel(*F, 36, 66, 32.6, 35.2, WHITE, 0.7)
    for p, q in (((94, -50), (94, 50)), ((74, 73), (-60, 73))): L = math.dist(p, q); m.panel(p, q, 4, L - 4, 5, 30, br); m.panel(p, q, L * 0.35, L * 0.65, 5, 30, gl, 0.6)
    a = math.radians(-13); c, s = math.cos(a), math.sin(a); P = lambda x, y: (17 + x * c - y * s, 4 + x * s + y * c)   # the arched roof over the bowl, turned a little on the block
    H = 57; n = 14; ys = [-H + 2 * H * k / n for k in range(n + 1)]; half = lambda y: 54 - max(0, abs(y) - 42) * 0.95; Z = lambda y: 44 + 5 * (1 - (y / H) ** 2)
    for y0, y1 in zip(ys, ys[1:]):
        m.face([(*P(-half(y0), y0), Z(y0)), (*P(half(y0), y0), Z(y0)), (*P(half(y1), y1), Z(y1)), (*P(-half(y1), y1), Z(y1))], (226, 228, 230))
        for sg in (-1, 1): m.face([(*P(sg * half(y0), y0), 35), (*P(sg * half(y1), y1), 35), (*P(sg * half(y1), y1), Z(y1)), (*P(sg * half(y0), y0), Z(y0))], bk)
    for y in (-H, H): m.face([(*P(-half(y), y), 35), (*P(half(y), y), 35), (*P(half(y), y), Z(y)), (*P(-half(y), y), Z(y))], bk)
    for u, v in ((-50, 45), (-52, -5), (82, 20), (82, -30), (45, 64), (25, -66)): m.box(u - 4, u + 4, v - 5, v + 5, 35, 38.5, (164, 166, 168))


@nj('Cathedral Basilica (Newark)', None, None, 69.6)                                                         # u runs from the front (the towers) to the apse
def cathedral(m):
    st, sh, rf, gl = (226, 222, 212), (196, 192, 182), (124, 132, 138), (74, 84, 108); C = -10
    m.box(-62, 6, C - 14, C + 14, 0, 16.5, st, sh)                                                            # aisles
    for s in (-1, 1):
        v = C + s * 14; w = C + s * 9
        for u0, u1 in ((-62, -19), (-3, 8)): m.face([(u0, v, 16.5), (u1, v, 16.5), (u1, w, 20.5), (u0, w, 20.5)], rf)
    def body(u0, u1, v0, v1, al):
        m.box(u0, u1, v0, v1, 0, 31, st, False); m.gable(u0, u1, v0, v1, 31, 41, rf, st, al, 0.5)
    body(-64, 9, C - 9, C + 9, 'u'); body(-18, -4, -35, 14, 'v')
    n = 7; half = lambda r: [(9 + r * math.sin(math.pi * k / n), C - r * math.cos(math.pi * k / n)) for k in range(n + 1)]   # the round apse with its ring of chapels
    for r, z in ((17, 13), (14, 17), (9, 31)): m.prism(half(r), 0, z, st, sh)
    a = half(9)
    for p, q in zip(a, a[1:]): m.face([(*p, 31), (*q, 31), (9, C, 41)], rf)
    for p, q in zip(a, a[1:]): m.arch(p, q, math.dist(p, q) / 2, 1.8, 20, 29, gl, pointed=True)
    m.box(20, 36, C - 4, C + 4, 0, 11, st, False); m.gable(20, 36, C - 4, C + 4, 11, 15, rf, st, 'u', 0.3)
    for k in range(6):                                                                                      # bays of the nave: a tall window, a buttress and its flying arch
        u = -58.5 + 7 * k
        for s, e in ((-1, 1), (1, -1)):
            wall = lambda d, a0=u: ((a0 - 3.5 * e, C + s * d), (a0 + 3.5 * e, C + s * d))
            p, q = wall(9); m.arch(p, q, 3.5, 3, 21.5, 29.6, gl, pointed=True); p, q = wall(14); m.arch(p, q, 3.5, 2.8, 5, 13.5, gl, pointed=True)
            b = u + 3.5
            if b < -20:
                v0, v1 = sorted((C + s * 13.6, C + s * 16.6)); m.box(b - 0.7, b + 0.7, v0, v1, 0, 20, st); m.spire(b, C + s * 15.6, 1.1, 20, 25, sh)
                for t0, t1 in ((-0.35, 0.35),):
                    m.face([(b + t0, C + s * 14.6, 20), (b + t1, C + s * 14.6, 20), (b + t1, C + s * 9, 27.5), (b + t0, C + s * 9, 27.5)], sh)
                    m.face([(b, C + s * 14.6, 20), (b, C + s * 9, 27.5), (b, C + s * 9, 25.5), (b, C + s * 14.6, 18)], sh)
    for v, out, (p, q) in ((14, 1, ((-4, 14), (-18, 14))), (-35, -1, ((-18, -35), (-4, -35)))):                # the transept fronts: a rose, a porch, corner turrets
        m.arch(p, q, 7, 9, 12, 22, gl, pointed=True); m.disc_on(p, q, 7, 27, 3.7, gl); m.disc_on(p, q, 7, 27, 1.1, st, 0.6)
        for u in (-18, -4): m.rev(u, v, [(1.9, 0, st), (1.9, 38, sh), (2.2, 38, sh), (2.2, 39, sh), (0, 47, sh)], 8, 0.5)
        v0, v1 = sorted((v, v + out * 3)); m.box(-15.5, -6.5, v0, v1, 0, 9, st, False); m.gable(-15.5, -6.5, v0, v1, 9, 14, rf, st, 'v'); w = v + out * 3
        m.arch(*(((-6.5, w), (-15.5, w)) if out > 0 else ((-15.5, w), (-6.5, w))), 4.5, 4.4, 0.3, 8.6, DARK, pointed=True)
    F = ((-64, C + 9), (-64, C - 9)); m.disc_on(*F, 9, 25, 6, gl, 0.4, 20); m.disc_on(*F, 9, 25, 1.7, st, 0.8)     # the great rose between the towers
    for k in range(10): a = math.pi * k / 5; m.disc_on(*F, 9 + 3.9 * math.cos(a), 25 + 3.9 * math.sin(a), 0.42, st, 0.8, 8)
    m.box(-67, -64, C - 8, C + 8, 0, 14, st)
    for k in (-1, 0, 1): m.arch((-67, C + 8), (-67, C - 8), 8 + k * 5.2, 3.8, 0.3, 10.5 if k else 12.5, DARK, pointed=True)
    for tv in (5, -24):                                                                                      # the two towers stand cornerwise to the front, as they really do
        q = 5.9 * math.sqrt(2); T = lambda r: [(-64 + r, tv), (-64, tv + r), (-64 - r, tv), (-64, tv - r)]
        m.prism(T(q), 0, 47, st, sh); t = ccw(T(q))
        for z in (17, 31, 46): m.cornice(t, z, 0.8, 0.4, sh)
        for p, r in zip(t, t[1:] + t[:1]):
            L = math.dist(p, r)
            m.arch(p, r, L / 2, 2.4, 5, 14, gl, pointed=True); m.arch(p, r, L / 2, 2.4, 20, 29, gl, pointed=True)
            for s in (L * 0.32, L * 0.68): m.arch(p, r, s, 2.3, 33.5, 44.5, DARK, pointed=True)
        for c in t:
            k = 0.9; cu, cv = -64 + (c[0] + 64) * k, tv + (c[1] - tv) * k; m.rev(cu, cv, [(1.7, 0, st), (1.6, 52, sh), (1.9, 52, sh), (0, 61, sh)], 8, 0.5)
        m.rev(-64, tv, [(5.6, 47, st), (5.4, 62, sh), (6, 62, sh), (6, 63, sh), (4.6, 63, (150, 172, 160)), (0, 70.7, (150, 172, 160))], 8, 0.5)      # an octagon, open on every side
        o = disc(-64, tv, 5.6, 8, 0.5)
        for p, r in zip(o, o[1:] + o[:1]): m.arch(p, r, math.dist(p, r) / 2, 2.2, 49.5, 60, DARK, pointed=True)
    m.rev(-11, C, [(2.4, 39, COPPER), (2.2, 49, COPPER), (2.7, 49, COPPER), (2.7, 50, COPPER), (1.7, 50, COPPER), (0, 79, COPPER)], 8, 0.5)     # the copper fleche: 260 ft


@nj('New Jersey State House', None, None, 70.9)                                                               # State Street is at the +u end, the river at the other
def statehouse(m):
    st, sh, rf, win = (240, 230, 206), (216, 205, 180), (134, 138, 142), (104, 108, 114)
    def wing(u0, u1, v0, v1, z, ridge=None, rows=(2.5, 8, 13), roof=rf, col=st):
        r = m.box(u0, u1, v0, v1, 0, z, col, sh); m.cornice(r, z - 0.9, 0.9, 0.7, sh); m.allround(r, [k for k in rows if k + 3.4 < z], 1.4, 2.6, 3.7, win, margin=1.6)
        if ridge: m.hip(u0 + 1, u1 - 1, v0 + 1, v1 - 1, z, ridge, roof, 6)
    wing(-46, 38, 1, 15, 15, 18); wing(-32, 8, 18, 40, 12.5, 16); wing(11, 30, 14, 40, 12.5, 16)
    wing(-26, -4, -24, 1, 18, 20.5, col=(248, 244, 234)); wing(-4, 9, -24, 1, 11); wing(9, 31, -24, 1, 18.5, 20.5, col=(248, 244, 234))
    m.box(-64, -43, -31, 30, 0, 2, sh)
    wing(39.5, 59.5, -32, 45, 20, 24.5, rows=(2, 7, 11.5, 16))
    E = ((59.5, -5), (59.5, 18)); m.box(59.5, 63.5, -5, 18, 0, 5, st); m.box(59.5, 63.5, -5, 18, 17, 19.5, st)     # the State Street portico
    for k in range(6): m.column(62.6, -4 + k * 4.2, 0.7, 5, 17, st)
    m.pediment((63.5, -5), (63.5, 18), 19.5, 23, 0.1, st, sh, rf); m.panel(*E, 1, 22, 5.5, 16.5, win); m.arch((63.5, -5), (63.5, 18), 11.5, 3.6, 0.3, 4.4, DARK)
    u, v = 33.5, 6.5; m.rev(u, v, [(7.6, 12, st), (7.6, 20.5, sh), (7.9, 20.5, sh), (7.9, 21.3, sh), (5.5, 21.3, (226, 214, 184)), (5.5, 29, sh), (6.8, 29, sh), (6.8, 30, sh), (5.7, 30, (226, 214, 184)), (5.7, 31.5, sh)], 24)
    for k in range(16): a = 2 * math.pi * k / 16; m.column(u + 6.3 * math.cos(a), v + 6.3 * math.sin(a), 0.32, 21.3, 29, WHITE, 6)
    o = disc(u, v, 5.5, 16, 0.5); [m.panel(p, q, 0.6, 1.55, 22.8, 27.8, win, 0.12) for p, q in zip(o, o[1:] + o[:1])]
    m.dome(u, v, 5.6, 31.5, 7.2, GOLD, 24, 7, 1.5); m.rev(u, v, [(1.5, 38.6, WHITE), (1.4, 41.6, GOLD), (1.8, 41.6, GOLD), (1.2, 42.6, GOLD), (0.2, 43.6, GOLD), (0, 45.4, GOLD)], 12)


@nj('Newark City Hall', None, None, 65.5)                                                                     # Broad Street and the stairs are at +v
def cityhall(m):
    st, sh, rf, win = (240, 232, 212), (214, 205, 184), (132, 138, 144), (100, 104, 110)
    b = m.prism([(-37, -22.5), (37, -22.5), (37, 22.5), (-37, 22.5)], 0, 24, st, rf); m.cornice(b, 23, 1.4, 0.9, sh); m.cornice(b, 7, 0.6, 0.4, sh)
    W = ((37, 22.5), (-37, 22.5)); inner = [((25, 22.5), (11, 22.5)), ((-11, 22.5), (-25, 22.5)), ((-25, -22.5), (-10, -22.5)), ((10, -22.5), (25, -22.5)), ((37, -10), (37, 10)), ((-37, 10), (-37, -10))]
    for p, q in inner: m.windows(p, q, (2.2,), 1.7, 3.4, 3.7, win, 0.6, True); m.windows(p, q, (9, 14.2, 18.8), 1.5, 3, 3.7, win, 0.6)
    for su in (-1, 1):                                                                                      # corner pavilions with mansards
        for sv in (-1, 1):
            u0, u1 = sorted((su * 24, su * 38)); v0, v1 = sorted((sv * 10, sv * 24)); r = m.box(u0, u1, v0, v1, 0, 25, st); m.cornice(r, 24.4, 1.2, 0.9, sh); m.hip(u0, u1, v0, v1, 25.6, 30, rf, 2.6)
            m.allround(r, (2.2,), 1.7, 3.4, 4, win, margin=0.8, arched=True); m.allround(r, (9, 14.2, 19), 1.6, 3.2, 4, win, margin=0.8)
    r = m.box(-11, 11, 10, 25, 0, 26, st); m.hip(-11, 11, 10, 25, 26, 30, rf, 2.6); F = ((11, 25), (-11, 25))      # the centre: three arched doors, columns, the stairs
    m.box(-11, 11, 25, 28, 0, 8, st)
    for k in range(3): m.arch((11, 28), (-11, 28), 4.6 + k * 6.4, 4, 0.4, 6.8, DARK); m.arch(*F, 4.6 + k * 6.4, 3.6, 9.5, 19, win)
    for u in (-9.8, -7.4, -3.4, -1.2 + 4.6, 7.4, 9.8): m.column(u, 26.6, 0.6, 8, 21, st)
    m.box(-11, 11, 25, 28, 21, 23.6, st); m.pediment((11, 28), (-11, 28), 23.6, 27.6, 0.1, st, sh, rf)
    for k in range(5): m.box(-10, 10, 28, 33 - k, 0.4 * k, 0.4 * (k + 1), sh)
    r = m.box(-10, 10, -33, -22, 0, 20.5, st, rf); m.allround(r, (4, 10, 15.5), 1.5, 3, 3.8, win); m.box(-6, 6, -26, -13, 20.5, 26, st, rf)
    m.box(-20, 20, -9, 9, 24, 27.5, st, rf); q = m.prism(chamfer(-10, 10, -10, 10, 2), 24, 31.5, st, sh); m.cornice(q, 30.7, 0.8, 0.5, sh)
    m.rev(0, 0, [(9, 31.5, st), (9, 35, sh), (9.5, 35, sh), (9.5, 35.8, sh)], 28); o = disc(0, 0, 9, 14, 0.5); [m.arch(p, r, math.dist(p, r) / 2, 1.8, 32, 34.8, win, 0.2, n=5) for p, r in zip(o, o[1:] + o[:1])]
    m.dome(0, 0, 9, 35.8, 7.2, GOLD, 28, 7, 1.7); m.rev(0, 0, [(1.7, 42.9, WHITE), (1.6, 45.4, GOLD), (2, 45.4, GOLD), (1.2, 46.5, GOLD), (0, 48.8, GOLD)], 12)


@nj('Hoboken Terminal', None, None)
def hoboken(m):
    cu, cu2, st, dk, rf = (136, 178, 158), (108, 146, 130), (228, 214, 186), (66, 74, 74), (150, 160, 154)
    shed = m.prism([(-219, 23), (-217.5, -80), (18, -77), (18, -67), (29, -67), (38, -78), (52, -53), (30, -40), (-20, 5), (-38, 25)], 0, 4.4, (120, 126, 122), rf)
    for k in range(8):                                                                                      # Lincoln Bush's train sheds: low vaults with a smoke slot down each track
        v = -76 + k * 12.3; m.vault(-217, -21, v + 0.8, v + 11.4, 4.4, 6.6, (170, 178, 172), rf, 'u', 6); m.box(-216, -22, v + 11.4, v + 13.1, 4.4, 4.9, dk)
    w = m.box(-20, 10, -42, 6, 0, 16, st, cu2); m.cornice(w, 15, 1.2, 0.8, cu)                                   # the waiting room, Beaux-Arts under a copper roof and a long skylight
    m.vault(-19, 9, -41, -7, 16, 21, cu, cu2, 'v', 10); m.vault(-11, 1, -38, -10, 20.2, 22, (178, 206, 210), cu2, 'v', 6)
    m.windows((10, -42), (10, 6), (3,), 3.6, 10, 6, PANE, 3, True); m.windows((-20, 6), (-20, -42), (6.5,), 3.6, 7.5, 6, PANE, 3, True); m.windows((-20, -42), (10, -42), (5,), 3.6, 8, 6, PANE, 2, True)
    m.prism([(-20, -42), (10, -42), (44, -68), (38, -78), (29, -72), (29, -67), (18, -67), (18, -77), (-20, -76)], 0, 8.5, st, rf)
    p = m.prism([(-19, 5), (-19, 37), (-35, 41), (-41, 31), (-34, 8), (-24, 3)], 0, 15.5, st, cu2); m.allround(p, (3, 9), 1.8, 3.6, 4, PANE)
    A, B, C, D = (8, 7), (58, 91), (117, 73), (30, -40)                                                         # the ferry house: down to the river, a green ridge along it
    f = [(10, 7), (60, 91), (117, 73), (102, 29), (83, -13), (59, -57), (52, -53), (44, -68), (10, -42)]
    m.prism(f, 0, 11.5, cu, rf)
    d = (0.514, 0.858); o = (0.858, -0.514); S = lambda s, t: (24 + d[0] * s + o[0] * t, 0 + d[1] * s + o[1] * t)
    for t0, t1, z0, z1, c in ((-4, -4, 11.5, 14.2, cu), (-4, 4, 14.2, 17.6, cu2), (4, 12, 17.6, 14.2, cu2), (12, 12, 14.2, 11.5, cu)): m.face([(*S(-22, t0), z0), (*S(88, t0), z0), (*S(88, t1), z1), (*S(-22, t1), z1)], c)
    for s in (-22, 88): m.face([(*S(s, -4), 11.5), (*S(s, 12), 11.5), (*S(s, 12), 14.2), (*S(s, 4), 17.6), (*S(s, -4), 14.2)], cu)
    for k in range(7):
        s = -10 + k * 14.5
        m.face([(*S(s - 2.4, 12.4), 11.5), (*S(s + 2.4, 12.4), 11.5), (*S(s + 2.4, 12.4), 15.5), (*S(s, 12.4), 17.4), (*S(s - 2.4, 12.4), 15.5)], cu); m.face([(*S(s - 1.4, 12.8), 12.2), (*S(s + 1.4, 12.8), 12.2), (*S(s + 1.4, 12.8), 15.2), (*S(s - 1.4, 12.8), 15.2)], PANE)
        for sg in (-1, 1): m.face([(*S(s + sg * 2.4, 12.4), 15.5), (*S(s, 12.4), 17.4), (*S(s, 6), 17.4), (*S(s + sg * 2.4, 8), 15.5)], cu2)
    river = [(59, -57), (83, -13), (102, 29), (117, 73)]                                                       # six great arches, one to each ferry slip
    for p, q in zip(river, river[1:]):
        L = math.dist(p, q)
        for s in (L * 0.26, L * 0.75): m.arch(p, q, s, 18, 0.3, 9.6, dk, 0.4, n=12); m.arch(p, q, s, 14.5, 0.3, 7.6, (40, 46, 48), 0.7, n=12)
        m.panel(p, q, 0, L, 10, 11.6, cu2, 0.6)
    m.windows((60, 91), (10, 7), (2.5,), 2.6, 6.5, 5, PANE, 3, True)
    u, v = 13, -23.5; br = (150, 112, 88); T = lambda r: rect(u - r, u + r, v - r, v + r)                       # the clock tower
    m.prism(T(4.2), 0, 38, br); m.cornice(T(4.2), 37.5, 1, 0.7, cu); m.prism(T(4.4), 38, 47, cu); m.cornice(T(4.4), 47, 1.1, 0.9, cu2); m.cap(T(4.4), 48.1, cu2)
    for t in (ccw(T(4.2)),):
        for p, q in zip(t, t[1:] + t[:1]):
            for z in (22, 26.5, 31): m.panel(p, q, 3.4, 5, z, z + 2.8, dk)
            for s in (0.4, 7.0): m.panel(p, q, s, s + 1, 18, 37, (126, 92, 72))
    for t in (ccw(T(4.4)),):
        for p, q in zip(t, t[1:] + t[:1]): m.disc_on(p, q, 4.4, 42.6, 3, WHITE, 0.3, 20); m.disc_on(p, q, 4.4, 42.6, 0.4, dk, 0.7, 8); m.panel(p, q, 4.2, 4.6, 42.6, 45, dk, 0.7); m.panel(p, q, 4.4, 6.2, 42.4, 42.8, dk, 0.7)
    m.prism(T(3.2), 48.1, 53, cu); t = ccw(T(3.2)); [m.arch(p, q, 3.2, 3.2, 48.4, 52.2, dk) for p, q in zip(t, t[1:] + t[:1])]
    m.cornice(T(3.2), 53, 0.6, 0.6, cu2); m.cap(T(3.2), 53.6, cu2); m.loft(T(3.4), 53.6, T(0.35), 63.5, cu2); m.loft(T(0.35), 63.5, T(0.02), 67.5, cu)


@nj('Boardwalk Hall', None, None, 27.6)                                                                       # the boardwalk and the sea are at v = -100
def boardwalk(m):
    st, sh, rf, win = (226, 212, 184), (200, 186, 158), (168, 176, 182), (92, 104, 116)
    m.box(-55, 54, -99, 92, 0, 13, st, sh)
    m.box(-47, 58, -55, 85, 13, 22, st, False); m.vault(-47, 58, -55, 85, 22, 45.5, rf, st, 'v', 20)              # the barrel roof: 137 m long with no column under it
    for k in range(9):                                                                                      # the ribs that show through it
        v = -48 + k * 16; m.vault(-47.3, 58.3, v - 0.5, v + 0.5, 22, 46, (144, 152, 160), (144, 152, 160), 'v', 20)
    m.box(-15, 30, 85, 98, 0, 38, st, sh)
    m.box(-26, 41, -96, -55, 0, 24, st, sh); m.hip(-25, 40, -95, -55, 24, 30, (140, 152, 160), 14); f = ((-26, -99.4), (41, -99.4))
    m.box(-26, 41, -99.4, -96, 0, 22, st); m.cornice(rect(-26, 41, -99.4, -95), 21, 1, 0.6, sh)
    for k in range(9): m.arch(*f, 9.5 + 6 * k, 4.6, 9, 18.6, win); m.panel(*f, 7.6 + 6 * k, 11.4 + 6 * k, 0.6, 5.2, DARK)
    m.box(-55, 54, -106, -99.4, 5.4, 6.8, sh); [m.box(u, u + 0.9, -105.6, -104.7, 0, 5.4, st) for u in range(-54, 54, 6)]     # the colonnade over the boardwalk
    for u in (-24, 39):                                                                                     # the two towers and their lanterns
        r = m.box(u - 5, u + 5, -102, -92, 0, 30, st); m.cornice(r, 29, 1.2, 0.6, sh); m.box(u - 3.8, u + 3.8, -100.8, -93.2, 30, 32, sh); m.arch((u - 5, -102), (u + 5, -102), 5, 3, 1, 9, DARK); m.panel((u - 5, -102), (u + 5, -102), 4, 6, 14, 24, win)
        m.rev(u, -97, [(2.5, 32, (170, 196, 204)), (2.5, 38, sh), (2.9, 38, sh), (2.9, 38.8, sh), (1.7, 40, sh)], 8, 0.5)
        o = disc(u, -97, 2.55, 8, 0.5); [m.panel(p, q, -0.2, 0.25, 32, 38, st, 0.12) for p, q in zip(o, o[1:] + o[:1])]
    m.windows((-55, 90), (-55, -96), (3, 8), 2.6, 3.4, 7, win, 4); m.windows((54, -96), (54, 90), (3, 8), 2.6, 3.4, 7, win, 4); m.windows((-55, -99), (-26, -99), (8.4,), 2.2, 3.4, 5, win); m.windows((41, -99), (54, -99), (8.4,), 2.2, 3.4, 5, win)


@nj('Nassau Hall', None, None, 17.2)                                                                          # Nassau Street is at +v
def nassau(m):
    st, sh, rf, win, cr = (188, 152, 116), (214, 196, 160), (128, 134, 140), (236, 230, 214), (246, 234, 200)
    b = m.box(-26, 29.5, -4.5, 13, 0, 11, st, False); m.hip(-26.4, 29.9, -4.9, 13.4, 11, 15.5, rf)
    m.box(-30.5, -26, -0.5, 6.4, 0, 9.4, st, rf); m.box(29.5, 33.5, 1.8, 10.8, 0, 9.4, st, rf)
    e = m.box(-5, 9.5, -21.5, -4.5, 0, 11, st, False); m.gable(-5, 9.5, -21.5, 0, 11, 15.3, rf, st, 'v', 0.4)
    m.box(-5, 9, 13, 15, 0, 12, st, False); m.gable(-5, 9, 4, 15, 12, 16.6, rf, st, 'v', 0.5); F = ((9, 15), (-5, 15))      # the centre bay: a pediment over the great arched window
    m.arch(*F, 7, 5.4, 4.6, 11.6, cr); m.arch(*F, 7, 3.8, 5.2, 10.8, DARK, 0.6); m.panel(*F, 5.8, 8.2, 0.4, 3.8, DARK); m.pediment((9.2, 15), (-5.2, 15), 12, 16.6, 0.3, cr, st, rf)
    for p, q in (((29.5, 13), (9.5, 13)), ((-5.5, 13), (-26, 13)), ((-26, -4.5), (-5.5, -4.5)), ((9.8, -4.5), (29.5, -4.5)), ((9.5, -21.5), (9.5, -4.5)), ((-5, -4.5), (-5, -21.5)), ((-5, -21.5), (9.5, -21.5))):
        m.windows(p, q, (1.3, 4.7, 8), 1.7, 2.3, 3.2, win, 0.8); m.windows(p, q, (1.55, 4.95, 8.25), 1.15, 1.8, 3.2, DARK, 0.8, off=0.45)
    for u in (-19, -10, 14, 23): m.box(u - 0.8, u + 0.8, 3.4, 5.2, 13, 18, st)                                    # chimneys
    u, v = 2, 4.4; m.box(u - 3, u + 3, v - 3, v + 3, 13, 18.6, cr); m.cornice(rect(u - 3, u + 3, v - 3, v + 3), 18.6, 0.5, 0.5, WHITE); m.cap(rect(u - 3, u + 3, v - 3, v + 3), 19.1, WHITE)
    br = (150, 128, 100); m.rev(u, v, [(2.4, 19.1, cr), (2.3, 25, WHITE), (2.9, 25, WHITE), (2.9, 25.6, br)], 8, 0.5); o = disc(u, v, 2.4, 8, 0.5); [m.arch(p, q, math.dist(p, q) / 2, 1.1, 20, 24.4, DARK, 0.15, n=5) for p, q in zip(o, o[1:] + o[:1])]
    m.rev(u, v, [(2.6, 25.6, br), (2.5, 26.6, br), (1.9, 27.9, br), (1.1, 28.6, cr), (1.0, 30.4, br), (1.25, 30.4, br), (0.7, 31.4, br), (0.15, 32, GOLD), (0.1, 34, GOLD)], 8, 0.5)


@nj('Old Queens', None, None, 21.9)
def oldqueens(m):
    st, rf, win = (196, 134, 100), (134, 138, 142), (246, 242, 232); r = m.box(-18, 18.5, -8.3, 8.3, 0, 12.8, st, False); m.cornice(r, 12.3, 0.6, 0.6, win); m.hip(-18.5, 19, -8.8, 8.8, 12.9, 15.6, rf, 7)
    for p, q in (((-18, -8.3), (18.5, -8.3)), ((18.5, 8.3), (-18, 8.3))):
        d, f = m._on(p, q); m.pediment(f(12, 0, 0.5)[:2], f(24.5, 0, 0.5)[:2], 12.9, 15.6, 0.1, win, st, rf)
        a, b = f(12.4, 0, 0)[:2], f(24.1, 0, 0)[:2]
        for s in (0, 3.7, 7.4, 11.1): m.panel(a, b, s, s + 0.6, 0, 12.6, (170, 112, 84), 0.5)
    m.allround(r, (1, 4.9, 9), 1.75, 2.6, 3.4, win, margin=1.3); m.allround(r, (1.25, 5.15, 9.25), 1.2, 2.1, 3.4, (96, 104, 112), margin=1.3, off=0.45)
    for u in (-12.5, 13): [m.box(u - 1, u + 1, v - 0.6, v + 0.6, 12.8, 17.6, st) for v in (-5, 5)]
    m.box(-2.2, 2.2, -2.2, 2.2, 14, 17, WHITE); m.cornice(rect(-2.2, 2.2, -2.2, 2.2), 17, 0.35, 0.4, WHITE); m.cap(rect(-2.2, 2.2, -2.2, 2.2), 17.35, WHITE)
    m.rev(0, 0, [(1.9, 17.3, WHITE), (1.85, 20.6, WHITE), (2.3, 20.6, WHITE), (2.3, 21, WHITE), (1.9, 21, WHITE), (1.6, 22.2, WHITE), (0.8, 23, WHITE), (0.15, 23.3, GOLD), (0.1, 25.4, GOLD)], 8, 0.5)
    o = disc(0, 0, 1.9, 8, 0.5); [m.arch(p, q, math.dist(p, q) / 2, 0.9, 17.9, 20.2, DARK, 0.12, n=5) for p, q in zip(o, o[1:] + o[:1])]


@nj('Newark Penn Station', None, None, 43.6)                                                                  # u runs along the tracks, the front is at v = 66
def newarkpenn(m):
    st, sh, rf, win = (232, 220, 196), (208, 194, 168), (170, 166, 156), (86, 98, 110)
    m.prism([(-96, -31), (-48, -31), (173, -35), (178, 36), (77, 42), (-14, 41), (-80, 37), (-96, 35)], 0, 6.5, sh, (172, 168, 160))     # (the viaduct runs on south-west; cut short here)
    for v in (-16, 0, 16, 32): m.box(-95, 172, v - 1.6, v + 1.6, 6.5, 6.9, (112, 108, 104))                    # the tracks
    for v0, v1, z0, z1, u0, u1 in ((-29, -17, 10.5, 12.5, -84, 170), (-15, -1, 10.5, 12.5, -84, 170), (1, 15, 13, 17, -10, 152), (17, 29, 10.5, 12.5, -78, 172)):   # the platforms and their long roofs, the arched shed in the middle
        m.vault(u0, u1, v0, v1, z0, z1, (182, 188, 190), (150, 156, 160), 'u', 8)
        for u in range(int(u0) + 4, int(u1), 14):
            for v in (v0 + 1.5, v1 - 1.5): m.box(u, u + 0.7, v - 0.35, v + 0.35, 6.5, z0 + 0.6, (120, 126, 130), False)
    b = m.box(-14, 78, 36, 65, 0, 18.5, st, rf); m.cornice(b, 17, 1.5, 0.8, sh); m.parapet(b, 18.5, 1.4, 1, st, rf); m.box(4, 60, 42, 58, 18.5, 23, st, rf)
    m.box(-14.6, -2, 35.6, 65.8, 0, 20.4, st, rf); m.box(66, 78.6, 35.6, 65.8, 0, 20.4, st, rf); F = ((78, 65), (-14, 65))
    for k in range(11):
        s = 16.6 + k * 5.4
        if abs(s - 46) > 5: m.panel(*F, s, s + 3.6, 5, 15.5, win); m.panel(*F, s, s + 3.6, 9.8, 10.5, st, 0.5)
    m.box(26, 38, 65, 66.4, 0, 19.5, st); G = ((38, 66.4), (26, 66.4)); m.arch(*G, 6, 8.4, 5, 15.6, win); m.disc_on(*G, 6, 17.6, 1.3, WHITE); m.box(27, 37, 63, 66.4, 19.5, 22, st)
    for a, b2 in ((-14.6, -2), (66, 78.6)): m.arch((b2, 65.8), (a, 65.8), 6.3, 4.4, 5, 14.5, win)
    m.box(2, 62, 65, 70, 4, 4.7, (120, 124, 128))
    for p, q in (((-14.6, 65.8), (-14.6, 35.6)), ((78.6, 35.6), (78.6, 65.8))): m.windows(p, q, (5,), 3.2, 10, 5.6, win, 3)


def main(names):
    lm = {l['n']: l for l in json.load(open(os.path.join(ROOT, 'data/nj-landmarks.json')))}
    for reg, fn in ((NYC, 'data/landmark-meshes.json'), (NJ, 'data/nj-landmark-meshes.json'), (TOW, 'data/tower-meshes.json')):
        if names and not set(names) & set(reg): continue
        p = os.path.join(ROOT, fn); old = json.load(open(p)) if os.path.exists(p) else {'v': 2, 't': []}
        by = {t['n']: t for t in old['t']}
        for n, (f, lon, lat, ang, at) in reg.items():
            if names and n not in names: continue
            if lon is None: lon, lat = by[n]['lon'] if n in by else lm[n]['p'][0], by[n]['lat'] if n in by else lm[n]['p'][1]
            m = Model(n, lon, lat, ang, at); f(m); m.skirt() if reg is NJ else None; by[n] = m.pack()   # (New Jersey is drawn over real relief)
            t = by[n]
            print(f"  {n:30s} {t['tris']:6d} triangles  {t['h']} m")
        json.dump({'v': 2, 't': list(by.values())}, open(p, 'w'), separators=(',', ':')); print(fn, os.path.getsize(p) // 1024, 'KB')


if __name__ == '__main__':
    main(sys.argv[1:])
