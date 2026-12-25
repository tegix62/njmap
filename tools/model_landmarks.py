#!/usr/bin/env python3
"""Landmarks modelled by hand: Manhattan ones into data/landmark-meshes.json, New Jersey ones into data/nj-landmark-meshes.json,
quiz towers into data/tower-meshes.json.

  python3 tools/model_landmarks.py [name ...]      (all of them without names)

Not drawn from memory: the footprint is the building's own (city data / Overture), the heights and roof lines are read off aerial LiDAR
height maps (tools/lidar_heightmap.py), and the facade is set out from its photograph (img/landmarks). The LiDAR is used as a tape measure
and not as the shape: tracing its points gave lumps. Window counts and ornament are simplified.
"""
import numpy as np
import json, math, os, sys
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from modelkit import Model, rect, disc, chamfer, squircle, ccw
from shapely.geometry import box as sbox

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


def strips(m, p, q, z0, z1, bays, w, col, sp, floor=3.4, margin=2.0, off=0.3):
    """Window bays as tall dark strips, a spandrel across them at every floor."""
    d = math.dist(p, q); g = (d - 2 * margin) / bays
    for k in range(bays):
        s = margin + g * (k + 0.5); m.panel(p, q, s - w / 2, s + w / 2, z0, z1, col, off)
        for i in range(1, int((z1 - z0) / floor) + 1): m.panel(p, q, s - w / 2, s + w / 2, z0 + i * floor - 1.1, min(z1, z0 + i * floor), sp, off + 0.2)


@tower('Waldorf Astoria', -73.97394, 40.75655, -29)                                                          # u runs from Park Avenue (u = -15) to Lexington, v north from 49th to 50th Street
def waldorf(m):
    st, br, sh, win, sp, cop, gold, rf = (218, 210, 194), (206, 196, 180), (190, 180, 162), (84, 92, 102), (160, 156, 148), (120, 160, 146), (206, 168, 84), (176, 172, 164)
    def blk(u0, u1, v0, v1, z0, z1, c=st, base=0.0):
        r = m.box(u0, u1, v0, v1, z0, z1, c, rf); m.cornice(r, z1 - 0.9, 0.9, 0.35, sh)
        for p, q in zip(r, r[1:] + r[:1]):
            d = math.dist(p, q); n = int((d - 2) // 4.4)
            if n and z1 - max(z0, base) > 8: strips(m, p, q, max(z0, base) + 1, z1 - 2.4, n, 2.2, win, sp, 3.6, 1)
    b = m.box(-15.5, 108, -12, 51.5, 0, 14.4, st, rf); m.allround(b, (1,), 2.8, 7.4, 5.6, win, margin=3); m.allround(b, (10.8,), 1.8, 2.4, 2.8, win, margin=3); m.cornice(b, 13.9, 0.5, 0.15, sh)
    blk(33, 58, -12, 22, 0, 24.4)
    blk(-15.5, 3, -12, 50.5, 0, 60.6, base=15); blk(-13, 3, -9.5, 45.5, 60.6, 67.5); [blk(-12, 1.5, a, c, 67.5, 73.6) for a, c in ((-2, 8), (31, 40))]                 # the slab on Park Avenue
    blk(89, 108, -12, 50.5, 0, 40.8, base=15); blk(88, 104.5, -5, 43, 40.8, 52); blk(88, 101.5, -5, 43, 52, 67)                                                  # and the one on Lexington
    for a, c, z in ((16, 33, 51), (58, 76, 41.5)): blk(a, c, -12, 51, 0, z, base=15); blk(a, c, -8.5, 44, z, 66)
    m.box(3, 16, 10, 27, 14, 69.6, st, rf); m.box(76, 89, 10, 27, 14, 68.6, st, rf)
    for a, c, d, e in ((16, 33, 10, 33), (58, 76, 58, 81.5)): blk(a, c, 0, 39.5, 66, 130, br); blk(d, e, 9.5, 25.5, 69, 151, br)                                    # the twin shafts
    blk(24, 67, 23, 42, 14, 153.5, br, 22); [blk(a, c, 25, 42, 153.5, 157.5, br) for a, c in ((25, 33.5), (56, 65.5))]
    for u in (24.8, 67.4):                                                                                       # the copper-topped lanterns
        v = 18.8; m.rev(u, v, [(8, 151, br), (8, 165, br), (7.6, 165, sh), (7.6, 169, sh), (6.4, 169, br), (6.4, 173, cop), (5.2, 174.4, cop), (5, 178, cop), (3.6, 180.6, cop), (3.3, 183, cop), (1.6, 185.2, cop), (1.2, 188, cop), (0.2, 191, cop)], 8, 0.5)
        o = disc(u, v, 8, 8, 0.5); [m.panel(p, q, math.dist(p, q) / 2 + d - 0.6, math.dist(p, q) / 2 + d + 0.6, 153, 163.6, win) for p, q in zip(o, o[1:] + o[:1]) for d in (-1.5, 1.5)]
    F = ((-15.5, 50.5), (-15.5, -12)); c = 31.25                                                                # the Park Avenue door: three gilded grilles over a marquee
    m.panel(*F, c - 8, c + 8, 0, 20, st, 0.55)
    for d in (-4.6, 0, 4.6): m.panel(*F, c + d - 1.5, c + d + 1.5, 4.4, 8.8, gold, 0.8); m.panel(*F, c + d - 1.5, c + d + 1.5, 0, 3.4, win, 0.8); m.panel(*F, c + d - 1.5, c + d + 1.5, 15, 19, sp, 0.8)
    m.panel(*F, c - 6, c + 6, 11.8, 12.8, gold, 0.8); m.box(-19, -15.5, 19.25 - 7, 19.25 + 7, 3.5, 4.2, gold)
    m.best((-0.55, -1), (44, 18), 0, 0)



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
    W = ((0, 0), (40, 0)); m.best((0.3, -1), (18, 12), 62, 66)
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
    L, W = 56, 14.2; m.best((-1, 0.45), (26, 0), 60, 66)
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


def arched(s, w, z0, z1, pointed=False, n=12):
    """The shape of an arched opening, for cutting out of a wall."""
    r = w / 2
    if pointed: head = [(s + r * math.cos(t) * 2 - r, z1 - r * math.sqrt(3) + 2 * r * math.sin(t)) for t in [math.pi / 3 * k / 6 for k in range(7)]]; head += [(2 * s - x, y) for x, y in head[-2::-1]]
    else: head = [(s + r * math.cos(math.pi * k / n), z1 - r + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return Polygon([(s - r, z0), (s + r, z0)] + head)


@nyc('Carnegie Hall', -73.979913, 40.764996, -29)                                                            # Seventh Avenue is at u = -23, 57th Street at v = 33
def carnegie(m):
    br, tr, lt, win, rf = (204, 146, 104), (156, 104, 74), (220, 170, 128), (70, 66, 70), (150, 142, 132)
    N, W = ((9.5, 33), (-23, 33)), ((-23, 33), (-23, -13))
    b = m.box(-23, 9.5, -13, 33, 0, 34.4, br, rf); m.box(2, 9.5, -13, 31, 34.4, 40.6, br, rf)
    for z, h, o in ((4.4, 0.6, 0.4), (10.6, 0.8, 0.6), (16.6, 0.6, 0.4), (21.8, 0.5, 0.3), (26.4, 0.7, 0.9), (27.1, 0.8, 1.6), (33.4, 0.5, 0.7), (33.9, 0.6, 1.2)): m.cornice(b, z, h, o, tr)
    for p, q in (N, W):                                                                                       # the studios added on top: wide windows between piers
        d = math.dist(p, q); n = round(d / 5.4)
        for k in range(n): s = d * (k + 0.5) / n; [m.panel(p, q, s + x - 0.62, s + x + 0.62, 28.8, 32.6, win) for x in (-1.45, 0, 1.45)]; m.panel(p, q, s + d / n / 2 - 0.45, s + d / n / 2 + 0.45, 28, 33.4, tr, 0.25) if k < n - 1 else None
    # 57th Street: five doors under a marquee, five great arched windows, a gallery of paired arches
    for k in range(5):
        s = 3.6 + 4.7 * k; m.panel(*N, s - 1.7, s + 1.7, 0.4, 3.8, win); m.arch(*N, s, 4.1, 5.3, 10.3, tr, 0.3); m.arch(*N, s, 3.4, 5.3, 9.9, win, 0.5); m.panel(*N, s - 0.12, s + 0.12, 5.3, 9.8, tr, 0.7)
        for x in (-0.95, 0.95): m.arch(*N, s + x, 1.35, 12, 16.2, win, 0.5); m.panel(*N, s + x - 0.55, s + x + 0.55, 18, 20.8, win)
        m.panel(*N, s + 1.95, s + 2.75, 11.4, 21.6, lt, 0.35)
        if k in (1, 2, 3): m.arch(*N, s, 3, 22.6, 25.8, win, 0.45)
        else: [m.arch(*N, s + x, 1.2, 22.8, 25.4, win, 0.45) for x in (-0.95, 0.95)]
    m.box(-14.6, 8.6, 33, 37.4, 3.9, 4.7, (62, 60, 60)); m.box(-14, 8, 33, 34.2, 10.6, 12, tr)
    P = 26.4
    for x in (1.6, 4.4): m.arch(*N, P + x, 1.5, 22.8, 25.4, win, 0.45); m.arch(*N, P + x, 1.8, 17.8, 20.8, tr, 0.3); m.panel(*N, P + x - 1, P + x + 1, 12, 15.6, tr, 0.25)
    m.arch(*N, P + 3, 3, 0.2, 4.2, win, 0.5)
    # Seventh Avenue: mostly blind walls, and the stair that climbs across them under its hood
    for s in (1.8, 4.6, 41.2, 44): m.arch(*W, s, 1.5, 22.8, 25.4, win, 0.45); m.arch(*W, s, 1.8, 17.8, 20.8, tr, 0.3); m.panel(*W, s - 1, s + 1, 12, 15.6, tr, 0.25)
    for s in (0.35, 6.4, 39.4, 45.6): m.panel(*W, s - 0.35, s + 0.35, 0, 26.4, tr, 0.3)
    for k in range(8): s = 9.6 + 3.9 * k; m.arch(*W, s, 2.6, 22.6, 25.6, tr, 0.25) if k < 7 else None; m.panel(*W, s - 1.3, s + 1.3, 5.6, 9.6, tr, 0.2)
    for s in (9.6, 13.5): m.panel(*W, s - 1.4, s + 1.4, 12, 15.6, tr, 0.2)
    d, f = m._on(*W)
    for (s0, z0), (s1, z1) in (((15.5, 20.6), (19, 20.6)), ((19, 20.6), (28, 12.6)), ((28, 12.6), (39, 12.6))):
        a, c, e, g = f(s0, z0, 0), f(s1, z1, 0), f(s1, z1, 1.3), f(s0, z0, 1.3); lo = lambda t: (t[0], t[1], t[2] - 1.5); m.face([a, c, e, g], tr); m.face([lo(a), lo(c), lo(e), lo(g)], tr); m.face([g, e, lo(e), lo(g)], tr); m.face([a, g, lo(g), lo(a)], tr); m.face([c, e, lo(e), lo(c)], tr)
    for k in range(3): m.arch(*W, 30.5 + 3 * k, 1.6, 14, 18.4, win, 0.4)
    for s in (12, 20, 28, 36): m.panel(*W, s - 1.2, s + 1.2, 0.3, 3.8, win)
    # the two towers of 1894-96
    for a, z in (((-23, 17, -32, -13), 54.4), ((9.5, 25.5, 19.5, 33), 61.6), ((9.5, 19, -13, 19.5), 57.6)):
        r = m.box(*a, 0, z, br, rf); m.cornice(r, z - 4.6, 0.6, 0.5, tr); m.cornice(r, z - 1, 1, 1.4, tr); m.cornice(r, 27.1, 0.8, 0.8, tr); m.allround(r, [5.6 + 4.1 * k for k in range(int((z - 12) / 4.1))], 1.3, 2.3, 3.3, win, margin=1.6); m.allround(r, (z - 3.9,), 1.4, 2.4, 3.3, win, margin=1.6, arched=True)
    m.best((-1, 0.75), (0, 6), 74, 58)


@nyc('MoMA', -73.977011, 40.761186, -29)                                                                     # 53rd Street is at v = -18, the garden (v 18 to 45) on 54th
def moma(m):
    wh, gr, al, bk, gl, win, rf, stn = (232, 234, 234), (204, 208, 210), (188, 194, 198), (74, 78, 84), (118, 142, 154), (64, 76, 86), (196, 198, 196), (206, 206, 202)
    # the gallery blocks at either end, each ending in a high porch over the garden
    m.box(-98, -50, -18, 45, 0, 24.6, bk, rf); m.box(-98, -50, -12.5, 38, 24.6, 33.8, gr, rf); m.box(-50, -27, 18, 45, 0, 24.6, gr, rf); m.box(-50, -32, 18, 38, 24.6, 33.8, gr, rf)
    m.box(48, 75, 17, 44, 0, 24.6, gr, rf); m.box(50, 75, 18, 38, 24.6, 33, wh, rf); m.box(52, 75, 18, 25.5, 33, 35.8, wh, rf)
    for u0, u1, sg in ((-27, -19, 1), (36, 48, -1)):
        m.box(u0, u1, 17.5, 45, 23.6, 24.6, al, rf); m.box(u0, u1, 44, 45, 0, 24.6, al); w = u0 if sg > 0 else u1; P = ((w, 17.5), (w, 44)) if sg > 0 else ((w, 44), (w, 17.5))
        m.panel(*P, 0.3, 26, 0.4, 23.4, win, 0.3); [m.panel(*P, 0.3, 26, z, z + 0.5, wh, 0.5) for z in (4.6, 9.2, 13.8, 18.4)]; [m.panel(*P, s - 0.1, s + 0.1, 0.4, 23.4, al, 0.45) for s in range(3, 26, 3)]
        m.foot.append(rect(u0, u1, 17, 45))
    for F in (((-98, -18), (-50, -18)),): m.panel(*F, 2, 46, 0.4, 5, gl); [m.panel(*F, s - 0.08, s + 0.08, 5, 24, (100, 106, 112), 0.25) for s in range(4, 47, 4)]; m.panel(*F, 30, 46, 8, 22, gl, 0.3)
    # the middle, on 53rd Street: the white front of 1939 with its long bands of window, and the black glass of 1964 beside it
    m.box(-19, 36, -18, 8, 0, 25, wh, rf); m.box(-19, 36, -12, 2, 25, 31.6, wh, rf); m.box(18, 36, 2, 8, 25, 30.6, wh, rf); m.box(18, 36, 8, 17.5, 0, 25.4, al, rf); m.box(-19, 18, 8, 17.5, 0, 8, gl, rf); m.box(36, 48, -18, 8, 0, 17.4, gr, rf)
    F = ((-19, -18), (36, -18)); m.panel(*F, 0, 12, 0.3, 25, bk, 0.3); [m.panel(*F, s - 0.1, s + 0.1, 0.3, 25, al, 0.45) for s in (0.2, 3, 6, 9, 11.8)]
    m.panel(*F, 14, 53, 0.4, 4, gl); m.panel(*F, 15, 46, 6, 14.4, gl, 0.3); m.panel(*F, 15, 46, 9.8, 10.6, wh, 0.45); [m.panel(*F, 15, 52, z, z + 1.7, win, 0.3) for z in (16.4, 20)]
    m.box(-4, 34, -19.4, -11, 24.8, 25.5, wh); [m.box(u, u + 0.3, -18.6, -18.3, 22.6, 24.8, wh) for u in range(-3, 34, 6)]
    G = ((36, 17.5), (-19, 17.5)); m.panel(*G, 19, 54, 0.4, 6.8, gl); m.box(-19, 18, 17.5, 21, 7.4, 8, wh)
    # the sculpture garden, a step down behind its wall: marble, two pools, birches
    m.box(-19, 36, 21, 44, 0, 0.4, stn); m.box(-19, 36, 44.2, 45, 0, 4.4, al); m.foot.append(rect(-19, 36, 17, 45))
    for a in ((-8, 8, 24, 27.5), (6, 22, 36, 39)): m.box(*a, 0.4, 0.55, (92, 128, 140))
    for u, v, r in ((-12, 39, 3.2), (-5, 41, 2.6), (0, 38, 3.4), (12, 31, 2.8), (17, 41, 3), (25, 39, 3.2), (28, 28, 2.6), (30, 41, 2.8), (-13, 30, 2.4)): m.box(u - 0.15, u + 0.15, v - 0.15, v + 0.15, 0.4, 4, (150, 140, 120)); m.rev(u, v, [(0.6, 3, GRASS), (r, 5.6, GRASS), (r * 0.85, 8.6, (120, 172, 96)), (0.2, 11, (120, 172, 96))], 7)
    m.best((0.2, 1), (4, 16), 96, 46)


@nyc("Macy's Herald Square", -73.989114, 40.750817, -29)                                                     # Broadway slants along u = 104 - 0.39 v, Seventh Avenue is at u = -105; 34th Street at v = -31, 35th at v = 33
def macys(m):
    lm, sh, br, win, cop, rf, tan, t2, red = (222, 212, 192), (196, 184, 162), (150, 98, 82), (76, 80, 86), (104, 132, 120), (176, 170, 160), (206, 192, 168), (184, 170, 146), (206, 38, 46)
    B = lambda v: 104 - 0.39 * v
    g = ccw([(-17, -31), (98, -31), (98, -23), (B(-23), -23), (B(33), 33), (-17, 33)]); m.foot.append(g)
    m.loft(g, 0, g, 11, lm); m.loft(g, 11, g, 34.6, br); m.loft(g, 34.6, g, 48.6, lm); m.parapet(g, 48.6, 1.2, 1, cop, rf)
    for z, h, o, c in ((10.2, 0.8, 0.6, sh), (34.2, 0.9, 0.9, sh), (37.6, 0.4, 0.4, sh), (46.4, 0.8, 0.8, sh), (47.2, 1.4, 1.7, cop)): m.cornice(g, z, h, o, c)
    for p, q in (((-17, -31), (98, -31)), ((B(-23), -23), (B(33), 33)), ((B(33), 33), (-17, 33))):
        d = math.dist(p, q); n = round((d - 12) / 6.1); w = (d - 12) / n
        for s in (3, d - 3):                                                                                   # the brick ends, a pedimented window in each
            m.panel(p, q, s - 0.8, s + 0.8, 24, 27.4, win); m.panel(p, q, s - 1.3, s + 1.3, 23.2, 24, lm, 0.4); _, f = m._on(p, q); m.face([f(s - 1.6, 27.8, 0.4), f(s + 1.6, 27.8, 0.4), f(s, 29.4, 0.4)], lm); [m.panel(p, q, s - 0.8, s + 0.8, z, z + 3, win) for z in (13, 18, 30.4)]; m.arch(p, q, s, 2.2, 38.8, 44.8, win); m.panel(p, q, s - 1.8, s + 1.8, 0.4, 8.6, win)
        for k in range(n):
            s = 6 + w * (k + 0.5); m.panel(p, q, s - w / 2 + 0.7, s + w / 2 - 0.7, 11, 34.2, lm, 0.3)
            for z in (12.2, 17.7, 23.2, 28.7): [m.panel(p, q, s + x - 0.7, s + x + 0.7, z, z + 4, win, 0.55) for x in (-1.55, 0, 1.55)]
            m.arch(p, q, s, 3.2, 38.6, 45, win); m.panel(p, q, s - 0.12, s + 0.12, 38.6, 44.8, lm, 0.5); m.panel(p, q, s - w / 2 + 0.6, s + w / 2 - 0.6, 0.4, 4.6, win); m.panel(p, q, s - w / 2 + 0.6, s + w / 2 - 0.6, 5.6, 9.4, win)
    for p, q, ss in (((98, -31), (98, -23), (2.4, 5.6)), ((98, -23), (B(-23), -23), (4, 10.5))): [m.arch(p, q, x, 2.4, 38.6, 45, win) for x in ss]      # the notch above the corner shop
    for a, z in (((4, 58, -20, -8), 54.3), ((10, 48, -2, 7), 54.6), ((56, 90, 19, 28), 53), ((56, 86, -22, -12), 53.6), ((16, 31, 11, 19), 58), ((74, 100, -5, 1), 53)): m.box(*a, 48.6, z, sh, rf)
    # the corner Macy's never managed to buy, under its big red sign
    c = m.box(98, 114.5, -31, -23, 0, 14, lm, rf); m.allround(c, (0.5,), 2.6, 4, 3.6, win, margin=0.8); m.box(97.8, 115, -31.6, -22.8, 13, 30, red, (236, 236, 232)); q = ((97.8, -31.6), (115, -31.6)); e = ((115, -31.6), (115, -22.8))
    for F in (q, e): L = math.dist(*F); [m.panel(*F, L * 0.18, L * 0.82, z, z + 1.1, WHITE) for z in (26, 24, 22)]; m.panel(*F, L * 0.3, L * 0.8, 15.6, 17.2, WHITE)
    # the additions of 1924-31, towards Seventh Avenue
    def bl(a, z0, z1, wn=True):
        r = m.box(*a, z0, z1, tan, rf); m.cornice(r, z1 - 1, 1, 0.5, t2)
        if wn: m.allround(r, [z0 + 2 + 4.6 * k for k in range(int((z1 - z0 - 3) / 4.6))], 2.6, 2.8, 4.4, win, margin=2)
    bl((-105, -17, -31, 24.5), 0, 59.6); bl((-87, -17, 24.5, 33), 0, 45); bl((-65, -55, 24.5, 33), 45, 59.6, False); bl((-34, -17, 24.5, 33), 45, 59.6, False); m.box(-105, -87.5, 25, 33, 0, 7.4, t2, rf)
    bl((-104, -17.5, -26, 20), 59.6, 67.6); bl((-101.5, -18, -24.5, 19), 67.6, 87.4); bl((-78, -19, -21, 9), 87.4, 92.4, False); bl((-97, -58, 10, 23.5), 67.6, 96.2)
    m.box(-17, 3, -24, 25, 48.6, 56, tan, rf); m.box(-7, 3, -13, 17, 56, 60.7, tan, rf)
    m.best((1, -0.62), (56, 0), 150, 64)


@nyc('Vessel', -74.00216, 40.753805, -29)
def vessel(m):
    """80 landings on 16 levels are five a level, 154 flights are about ten between two levels: every landing meets the ends of two on the next level,
    which stand half a step round. The flights run about 4.8 m, so the landings grow longer as the ring widens from 15 m to the 46 m of its footprint."""
    cu, tr = (204, 122, 82), (92, 84, 80)
    N = 16; rise = 45.7 / N; R = lambda k: 7.6 + 13.6 * (k / N) ** 0.92; run = 4.9
    at = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    def deck(a0, a1, r0, r1, z0, z1, n):
        """A piece of ring from angle a0 to a1, climbing z0 to z1: dark on top, polished copper on its sides and belly (the glass rails are left out)."""
        w, t = 1.25, 1.25
        for i in range(n):
            f, g = i / n, (i + 1) / n; A, B = a0 + (a1 - a0) * f, a0 + (a1 - a0) * g; ra, rb = r0 + (r1 - r0) * f, r0 + (r1 - r0) * g; za, zb = z0 + (z1 - z0) * f, z0 + (z1 - z0) * g
            if A > B: A, B, ra, rb, za, zb = B, A, rb, ra, zb, za
            i0, o0, o1, i1 = at(ra - w, A, za), at(ra + w, A, za), at(rb + w, B, zb), at(rb - w, B, zb); lo = lambda p, d=t: (p[0], p[1], p[2] - d)
            m.face([i0, o0, o1, i1], tr); m.face([lo(i1), lo(o1), lo(o0), lo(i0)], cu); m.face([lo(o0), lo(o1), o1, o0], cu); m.face([lo(i1), lo(i0), i0, i1], cu)
    half = lambda k: max(0.6, (2 * math.pi * R(k) / 10 - run)) / 2 / R(k)
    for k in range(1, N + 1):
        z = rise * k
        for i in range(5):
            a = 2 * math.pi * (i + (k % 2) / 2) / 5; h = half(k) + 0.6 / R(k); deck(a - h, a + h, R(k), R(k), z, z, 3 if k > 7 else 2)
            for d in (-1, 1):                                                                                  # the two flights down to the level below
                b = a + d * math.pi / 5; e = half(k - 1) if k > 1 else -0.06; deck(a + d * half(k), b - d * e, R(k), R(k - 1), z, z - rise, 2)
    m.foot.append(disc(0, 0, R(N) + 1.3, 20)); m.best((-0.6, -1), (0, 0), 0, 66)


@nyc('Riverside Church', -73.96315, 40.81190, -29)                                                            # Riverside Drive is at u = -15 (the ground there is z = 0), 122nd Street at v = 65; the tower stands at the south end of the nave
def riverside(m):
    st, sh, lt, rf, win, dk = (204, 203, 192), (176, 175, 163), (220, 218, 207), (128, 136, 138), (72, 80, 92), (92, 86, 80)
    def pin(u, v, r, z0, z1, z2): m.box(u - r, u + r, v - r, v + r, z0, z1, st); m.spire(u, v, r * 1.25, z1, z2, sh)
    # the nave: a steep roof between rows of buttresses
    m.box(-13.6, 14.6, 10, 56, 0, 16, st, rf); nave = [(-11.6, 10), (12.6, 10), (12.6, 54), (6, 61.6), (-5, 61.6), (-11.6, 54)]; m.foot.append(nave)
    m.loft(nave, 0, nave, 35, st); m.cap(nave, 35, rf); m.cornice(nave, 33.4, 0.8, 0.4, lt); m.gable(-10.6, 11.6, 10, 50, 35, 45.6, rf, st, 'v')
    a = [(11.6, 50), (5.4, 60), (-4.4, 60), (-10.6, 50)]
    for p, q in zip(a, a[1:]): m.face([(*p, 35), (*q, 35), (0.5, 50, 45.6)], rf)
    m.rod((0.5, 50, 45.6), (0.5, 50, 50), 0.4, 0.4, dk)
    E, W = ((12.6, 10), (12.6, 54)), ((-11.6, 54), (-11.6, 10))
    for k in range(6):
        v = 16.5 + 7.3 * k
        for sg, x in ((-1, -11.6), (1, 12.6)):
            a, b = sorted((x, x + sg * 3)); m.box(a, b, v - 0.75, v + 0.75, 0, 25, st); m.spire(x + sg * 2.3, v, 1.1, 25, 29, sh); a, b = sorted((x, x + sg * 1.3)); m.box(a, b, v - 0.7, v + 0.7, 25, 34, st); pin(x + sg * 0.7, v, 0.65, 34, 36.6, 40)
        for F, s in ((E, v - 10 + 3.65), (W, 54 - v - 3.65)):
            if k < 5: [m.arch(*F, s + d, 1.9, 18, 31.4, win, pointed=True) for d in (-1.25, 1.25)]; m.disc_on(*F, s, 31.6, 0.7, win)
        for F, s in ((((14.6, 10), (14.6, 56)), v - 10 + 3.65), (((-13.6, 56), (-13.6, 10)), 56 - v - 3.65)):
            if k < 5: [m.arch(*F, s + d, 1.4, 4, 10.6, win, pointed=True) for d in (-1.1, 1.1)]
    # the apse on 122nd Street, two tall lancets to a side, and the two stair turrets
    A = [(12.6, 54), (6, 61.6), (-5, 61.6), (-11.6, 54)]
    for p, q in zip(A, A[1:]):
        d = math.dist(p, q) / 2
        for x in (-1.75, 1.75): m.arch(p, q, d + x, 2.5, 14.6, 31, win, pointed=True); m.arch(p, q, d + x * 0.62, 1.7, 4, 9.6, win, pointed=True); m.panel(p, q, d + x - 0.1, d + x + 0.1, 14.6, 29.6, lt, 0.35)
        m.disc_on(p, q, d, 10.8, 0.9, win); m.panel(p, q, 0, 2 * d, 12.2, 13.2, lt, 0.4)
    for u, v in A[1:3]: g = 1 if u > 0 else -1; m.box(u - 1.1, u + 1.1, v - 1.1, v + 1.5, 0, 27, st); pin(u, v, 0.9, 27, 36.5, 41.5)
    for k in range(3): pin(-2.3 + 2.8 * k, 61.4, 0.4, 35, 36.4, 38.4)
    for u in (-11.6, 12.4):
        m.rev(u, 54.4, [(3.4, 0, st), (3.4, 27, st), (2.9, 27, st), (2.9, 37, lt), (3.3, 37, lt), (3.3, 38, sh), (2.8, 38, sh), (0.1, 44.4, sh)], 8, 0.5); o = disc(u, 54.4, 2.9, 8, 0.5); [m.arch(p, q, math.dist(p, q) / 2, 1.1, 29.4, 36, win, pointed=True) for p, q in zip(o, o[1:] + o[:1])]
    m.box(-4, 5, 61, 64.6, 0, 13, st, rf); m.arch(*((5, 64.6), (-4, 64.6)), 4.5, 3, 0, 6.6, dk, pointed=True)
    # the tower: 22 storeys of bells and offices dressed as Chartres
    c = 0.5; sq = lambda h: rect(c - h, c + h, 0.4 - h, 0.4 + h)
    m.box(-13.4, 13.6, -13, 13, 0, 41.8, st, sh); m.box(-11, 12, -11, 12, 41.8, 48.7, st, sh)
    T = [(9.6, 48.7, 62), (9.2, 62, 81), (8.6, 81, 101), (8, 101, 113.8)]
    for h, z0, z1 in T:
        r = sq(h); m.prism(r, z0, z1, st, sh); m.cornice(r, z1 - 1.1, 0.8, 0.35, lt)
        for p, q in zip(r, r[1:] + r[:1]):
            d = math.dist(p, q) / 2
            for x in (-3.6, -1.2, 1.2, 3.6): m.arch(p, q, d + x, 1.5, z0 + 1.6, z1 - 2, win, pointed=True)
            for x in (-4.8, -2.4, 0, 2.4, 4.8): m.panel(p, q, d + x - 0.3, d + x + 0.3, z0, z1, lt, 0.5)
            for z in [z0 + 6.2 * i for i in range(1, int((z1 - z0) / 6.2))]: m.panel(p, q, d - 4.6, d + 4.6, z, z + 1, sh, 0.35)
    for su in (-1, 1):
        for sv in (-1, 1):
            for h, r, z0, z1 in ((9.6, 2.1, 41.8, 66), (9, 1.8, 66, 84), (8.4, 1.5, 84, 103)): u, v = c + su * h, 0.4 + sv * h; m.box(u - r, u + r, v - r, v + r, z0, z1, st); m.spire(u, v, r * 1.35, z1, z1 + 5, sh)
            pin(c + su * 7.4, 0.4 + sv * 7.4, 1.2, 103, 115.4, 119.4)
    for x in (-4.4, 0, 4.4): [pin(c + a, 0.4 + b, 0.55, 113.8, 114.8, 117.4) for a, b in ((x, 7.6), (x, -7.6), (7.6, x), (-7.6, x))]
    m.spire(c, 0.4, 9.6, 113.8, 118.4, rf)
    # the west door on Riverside Drive, after Chartres
    F = ((-13.4, 13), (-13.4, -13)); d, f = m._on(*F); s = 12.6
    for i, (w, h, o, k) in enumerate(((10.4, 14.4, 2.2, sh), (8.6, 13.2, 2.3, lt), (6.9, 12, 2.4, sh), (5.2, 10.8, 2.5, dk))): m.arch(*F, s, w, 0.6, h, k, o, pointed=True, n=12)
    m.box(-15.4, -13.4, 0.4 - 6.4, 0.4 + 6.4, 0, 12, st, sh); m.face([f(s - 6.4, 12, 2.05), f(s + 6.4, 12, 2.05), f(s, 20.4, 2.05)], lt); m.face([f(s - 6.4, 12, 2), f(s, 20.4, 2), f(s, 20.4, 0), f(s - 6.4, 12, 0)], sh); m.face([f(s + 6.4, 12, 0), f(s, 20.4, 0), f(s, 20.4, 2), f(s + 6.4, 12, 2)], sh)
    m.disc_on(*F, s, 30.5, 5, lt, 0.4, 20); m.disc_on(*F, s, 30.5, 4.3, win, 0.55, 20); [m.arch(*F, s + x, 1.4, 21.4, 24.6, win, pointed=True) for x in (-4, -2, 0, 2, 4)]
    for k in range(3): m.box(-18 + k, -13.4, -7, 7.8, 0, 0.3 * (k + 1), lt)
    # Christ Chapel, the parish house to the south, and the wing on Claremont Avenue
    m.box(-9.6, 16, -27, -13, 0, 8.4, st, rf); m.box(-6, 7.6, -27, -13, 0, 23, st, False); m.gable(-6, 7.6, -27, -13, 23, 28.4, rf, st, 'v')
    P = [(-11, -74), (29, -74), (29, -57), (12, -57), (12, -27), (-11, -27)]; m.foot.append(P); m.loft(P, 0, P, 32, st); m.cornice(P, 31, 1, 0.4, lt); m.cap(P, 32, rf); m.allround(P, [3 + 4.6 * k for k in range(6)], 1.5, 2.8, 3.4, win, margin=1.6, arched=True)
    for r in (rect(-9.6, 10.6, -72.6, -28.4), rect(10.6, 27.6, -72.6, -58.4)): m.hip(*[r[0][0], r[1][0], r[0][1], r[2][1]], 32, 35.6, rf, 2.4, sh)
    m.box(-14.6, -11, -74, -27, 0, 8.6, st, rf); m.box(12, 27, -57, -9, -4, 5.4, st, rf); m.box(27, 45, -74, -37, -4, 4.4, st, rf)
    Q = [(30.6, -3), (46, -3), (46, 65), (17, 65), (17, 50), (30.6, 50)]; m.foot.append(Q); m.loft(Q, -4, Q, 20.4, st); m.cap(Q, 20.4, rf); m.cornice(Q, 19.4, 1, 0.3, lt); m.allround(Q, [-1 + 4 * k for k in range(5)], 1.5, 2.4, 3.4, win, margin=1.4); m.box(33, 43, 23, 34, 20.4, 28.4, st, rf)
    m.box(-16, 46, -75, 65, -5, 0 - 0.05, (196, 192, 180))
    m.best((-1, 0.75), (2, 0), 0, 0)


@nyc("Grant's Tomb", -73.96305, 40.81345, -22)                                                                # its steps come down towards v = -32 and 122nd Street
def grant(m):
    g, sh, lt, win, rf, dk = (216, 210, 198), (188, 182, 168), (228, 224, 214), (96, 98, 104), (172, 172, 168), (70, 64, 60)
    b = m.box(-15.2, 14.8, -14.6, 15.4, 0, 19.6, g, sh); m.cornice(b, 16.4, 0.7, 0.5, lt); m.cornice(b, 17.1, 0.8, 1.1, lt); m.box(-14.4, 14, -13.8, 14.6, 19.6, 20.6, g, sh); m.cornice(b, 0, 1.6, 0.6, sh); m.cornice(b, 12, 0.6, 0.4, lt)
    m.box(-5.6, 5.2, -14.6, -12, 19.6, 22, lt)                                                                 # the block over the door: "Let us have peace" between two seated figures
    for u in (-3.2, 2.8): m.box(u - 1.3, u + 1.3, -15.2, -13.2, 17.9, 20.4, lt); m.box(u - 0.45, u + 0.45, -14.8, -13.6, 20.4, 22.6, lt)
    m.box(-1.5, 1.1, -15, -13.4, 17.9, 20.6, g)
    for p, q in (((14.8, -14.6), (14.8, 15.4)), ((14.8, 15.4), (-15.2, 15.4)), ((-15.2, 15.4), (-15.2, -14.6))):
        for k in range(8): s = 4 + 3.14 * k; m.panel(p, q, s - 0.55, s + 0.55, 1.6, 12, lt, 0.5)
        for k in range(3): s = 8.7 + 6.28 * k; m.panel(p, q, s - 1, s + 1, 4, 9, win); m.arch(p, q, s, 4, 13, 15.6, win, n=10)
    # the portico: ten Doric columns, six of them in front
    m.box(-10.8, 10.4, -20, -14.6, 0, 1.7, sh, lt); c = -0.2
    for k in range(6): m.column(c - 8.6 + 3.44 * k, -18.6, 0.85, 1.7, 10, g, 12)
    for k in (0, 1, 4, 5): m.column(c - 8.6 + 3.44 * k, -16, 0.85, 1.7, 10, g, 12)
    r = m.box(-10.6, 10.2, -19.8, -14.6, 10, 12.9, g, sh); m.cornice(r, 12.2, 0.7, 0.6, lt); m.cornice(r, 11, 0.3, 0.2, lt)
    F = ((-15.2, -14.6), (14.8, -14.6)); m.panel(*F, 13.6, 16.4, 1.7, 8, dk); [m.panel(*F, 15 + 3.44 * x - 0.9, 15 + 3.44 * x + 0.9, 1.7, 9, sh) for x in (-2, -1, 1, 2)]
    for k in range(8): m.box(-10.6, 10.2, -31 + 1.4 * k, -19.9, 0, 0.21 * (k + 1), lt)
    for u in (-12.6, 12.2): m.box(u - 1.8, u + 1.8, -30, -14.6, 0, 2, g, sh); m.box(u - 0.9, u + 0.9, -29.2, -27.2, 2, 3.2, lt); m.rev(u, -28.2, [(0.7, 3.2, lt), (0.9, 4.6, lt), (0.35, 5.4, lt), (0.05, 6, lt)], 8); [m.face(t, lt) for t in ([(u, -28.2, 4), (u + 2, -27.4, 6.4), (u + 0.4, -27.6, 3.4)], [(u, -28.2, 4), (u - 0.4, -27.6, 3.4), (u - 2, -27.4, 6.4)])]
    # the drum with its ring of columns, the attic, the stepped cone
    v = 0.6; m.rev(c, v, [(12.6, 20.6, sh), (12.6, 21.6, lt), (11.6, 22.4, lt), (11.6, 23.4, sh), (8.8, 23.4, g), (8.8, 31.4, g), (11, 31.4, lt), (11, 32.6, lt), (11.7, 32.6, lt), (11.7, 33.7, sh), (9.3, 33.7, g), (9.3, 36.6, lt), (9.8, 36.6, lt), (9.8, 37.4, sh)] + [x for k in range(7) for x in ((8.9 - 1.24 * k, 37.4 + 1.1 * k, rf), (8.5 - 1.24 * k, 38.5 + 1.1 * k, rf))] + [(0.5, 45.4, rf)], 36)
    for k in range(24): t = 2 * math.pi * k / 24; m.column(c + 10.4 * math.cos(t), v + 10.4 * math.sin(t), 0.55, 23.4, 31.4, lt, 8); t += math.pi / 24; o = disc(c, v, 8.8, 24, 0); m.panel(o[k], o[(k + 1) % 24], 0.6, 1.7, 25, 30, win, 0.15) if k % 2 else None
    m.best((-0.45, -1), (0, -4), 0, 66)


@nyc('Port Authority Bus Terminal', -73.99190, 40.75725, -29)                                                 # Eighth Avenue is at u = 142, Ninth beyond u = -102; 40th Street at v = -74, 41st at v = -4, 42nd at v = 73
def pabt(m):
    dk, sl, sl2, rf, br, col, gl, con, mesh = (86, 80, 86), (182, 180, 184), (150, 146, 152), (172, 170, 166), (164, 126, 104), (126, 66, 62), (70, 82, 94), (160, 156, 150), (124, 106, 102)
    # the south wing of 1950 with its roof car park, the north wing of 1979 spanning 41st Street, one steel box along Eighth Avenue
    S1 = [(-102, -70), (108, -70), (116, -64), (120, -52), (120, -26), (116, -14), (108, -8), (-102, -8)]; m.foot.append(S1)
    m.loft(S1, 0, S1, 29, br); m.parapet(S1, 29, 1, 0.8, br, rf); m.box(-102, 118, -75, -70, 0, 16.4, br, rf)
    m.box(104, 119, -73.8, -7, 0, 20, dk, rf)
    for z in (5.4, 11.4): m.panel((-102, -75), (118, -75), 2, 218, z, z + 3.2, gl)
    m.windows((-102, -75), (118, -75), (0.4,), 7, 3.8, 9, gl); m.windows((-102, -70), (108, -70), (18.6, 23.6), 7.6, 3, 9, gl)
    for z in (6, 12, 18, 23.6): m.panel((28, -8), (-102, -8), 2, 128, z, z + 3, gl)
    N1 = [(28, -8), (118, -8), (118, -74), (142, -74), (142, 73), (30, 73), (36, 0)]; N1 = ccw(N1); m.foot.append(N1)
    low = Polygon(N1).buffer(-3.2, join_style=2); q = ccw(list(low.exterior.coords)[:-1]); m.loft(q, 0, q, 6.6, gl); m.loft(N1, 6.6, N1, 21.6, dk); m.parapet(N1, 21.6, 0.9, 0.8, sl2, rf); m.cap(N1, 6.6, dk)
    m.cornice(N1, 6.2, 1.2, 0.7, (166, 120, 124)); m.cornice(N1, 21.4, 1.1, 0.8, sl)
    def truss(p, q, z0=7.4, z1=21.4, bay=12.4):
        d, f = m._on(p, q); n = round(d / bay); w = d / n; o = 0.9
        for i in range(n + 1): m.rod(f(i * w, z0, o), f(i * w, z1, o), 0.7, 0.7, sl, False); u, v, _ = f(min(max(i * w, 0.6), d - 0.6), 0, -0.6); m.box(u - 0.6, u + 0.6, v - 0.6, v + 0.6, 0, 6.4, col)
        for i in range(n):
            a, b = i * w, (i + 1) * w; m.rod(f(a, z0, o), f(b, z1, o), 0.75, 0.6, sl, False); m.rod(f(b, z0, o + 0.12), f(a, z1, o + 0.12), 0.75, 0.6, sl, False); m.rod(f(a, z0, 0.5), f((a + b) / 2, z1, 0.5), 0.35, 0.3, sl2, False); m.rod(f(b, z0, 0.5), f((a + b) / 2, z1, 0.5), 0.35, 0.3, sl2, False)
        for z in (12, 16.8): m.rod(f(0, z, 0.6), f(d, z, 0.6), 0.5, 0.4, sl2, False)
    truss((142, -74), (142, 73)); truss((142, 73), (30, 73)); truss((118, -74), (142, -74), bay=12)
    for p, q, a, b in (((142, -74), (142, 73), 112, 147.9), ((142, 73), (30, 73), -0.9, 24)):                  # the metal mesh round the 42nd Street corner, put up in 2011
        m.panel(p, q, a, b, 7.4, 21.6, mesh, 1.7); d, f = m._on(p, q); [m.rod(f(s, 7.4, 1.8), f(s + e, 21.6, 1.8), 0.3, 0.2, sl2, False) for s in range(int(a) + 1, int(b) - 11, 12) for s, e in ((s, 11), (s + 11, -11))]
    for v in range(-66, 70, 17): m.box(142, 145.4, v, v + 11, 4.4, 5, col)
    for a, z in (((46, 65, 12, 38), 33), ((108, 128, 10, 47), 33), ((104, 120, -54, -26), 34), ((-101, -84, -52, -26), 34)): m.box(*a, 20, z, con, rf)
    for u0, u1 in ((38, 71), (84, 116)): m.box(u0, u1, -10, -4, 20, 34, con, rf)
    for u in range(-90, 100, 11): m.box(u, u + 0.25, -66, -12, 29.02, 29.12, WHITE)
    for (v0, z0), (v1, z1) in (((-22, 16), (-15, 11)), ((-47, 16), (-38, 12))):                                   # the bus ramps from the Lincoln Tunnel, crossing Ninth Avenue
        for k in range(4):
            t, s = k / 4, (k + 1) / 4; a, b = (-101 - 56 * t, v0 + (v1 - v0) * t, z0 + (z1 - z0) * t), (-101 - 56 * s, v0 + (v1 - v0) * s, z0 + (z1 - z0) * s); m.rod(a, b, 9, 1.4, con)
            if k != 1: m.box(b[0] - 0.8, b[0] + 0.8, b[1] - 3, b[1] + 3, 0, b[2] - 0.6, con)
    m.best((1, 0.75), (112, 24), 118, 62)


@nyc("Bloomingdale's", -73.96700, 40.76200, -29)                                                              # Lexington Avenue is at u = -89, Third at u = 40; 59th Street at v = -18, 60th at v = 44
def blooming(m):
    blk, blk2, wh, st, sh, win, rf = (112, 112, 118), (74, 74, 82), (236, 234, 228), (206, 196, 178), (180, 170, 152), (112, 126, 138), (176, 172, 164)
    def blkd(a, z0, z1, c=st, wn=True):
        r = m.box(*a, z0, z1, c, rf); m.cornice(r, z1 - 0.9, 0.9, 0.4, sh)
        if wn and z1 - z0 > 6: m.allround(r, [z0 + 1.6 + 4.2 * k for k in range(int((z1 - z0 - 2) / 4.2))], 2.2, 2.6, 4.4, win, margin=1.6)
    blkd((-66, -2, -18, 12), 0, 33.6); blkd((-66, -20, 12, 44), 0, 40.6); blkd((-20, 0, 12, 44), 0, 18.6); blkd((-2, 40, -18, 44), 0, 28)
    blkd((-84, -20, 13, 38), 40, 50); blkd((-57, -30, 24.5, 33.5), 50, 62.6, st, False); blkd((-84, -70, -8, 14.4), 40, 55, st, False); blkd((-22, -8, 5, 11), 33, 43.6, st, False); blkd((6, 24, 26, 40), 28, 32, st, False); blkd((16, 36, -13, 24), 28, 31.6, st, False)
    # the black Art Deco front of 1931 on Lexington Avenue, turned a little way into both side streets
    r = m.box(-89, -66, -18, 44, 0, 39.4, blk, rf); m.loft(r, 39.4, r, 41, blk2); m.cap(r, 41, rf)
    for p, q in (((-89, 44), (-89, -18)), ((-89, -18), (-66, -18)), ((-66, 44), (-89, 44))):
        d, f = m._on(p, q); n = round(d / 5.2); w = d / n
        m.panel(p, q, 0, d, 0, 12.6, blk2, 0.12); m.panel(p, q, 0, d, 12.6, 13.6, wh, 1.2); m.face([f(0, 12.6, 0), f(d, 12.6, 0), f(d, 12.6, 1.2), f(0, 12.6, 1.2)], wh); m.face([f(0, 13.6, 1.2), f(d, 13.6, 1.2), f(d, 13.6, 0), f(0, 13.6, 0)], wh)
        for k in range(n):
            s = w * (k + 0.5); m.panel(p, q, s - 1.95, s + 1.95, 0.8, 4.4, wh, 0.2); m.panel(p, q, s - 1.75, s + 1.75, 1, 4.2, win, 0.3); m.panel(p, q, s - 1.7, s + 1.7, 6.2, 9.2, wh, 0.2)
            for z in [15 + 4.3 * i for i in range(6)]:
                m.panel(p, q, s - 1.35, s + 1.35, z, z + 2.9, wh, 0.2); [m.panel(p, q, s + x - 0.5, s + x + 0.5, z + y, z + y + 1.2, win, 0.3) for x in (-0.62, 0.62) for y in (0.15, 1.55)]
            m.panel(p, q, k * w - 0.55, k * w + 0.55, 13.6, 40.4, blk2, 0.55) if k else None
            if k % 2 == 0 and k: m.disc_on(p, q, k * w, 17.4, 0.75, wh, 0.75, 12); m.disc_on(p, q, k * w, 21.6, 0.75, wh, 0.75, 12)
    F = ((-89, 44), (-89, -18)); d, f = m._on(*F)
    for k in range(13): m.panel(*F, 18.6 + 1.95 * k, 19.9 + 1.95 * k, 10.4, 11.8, wh, 0.3)                       # the name, one block to a letter
    m.box(-92.5, -89, 8, 18, 4.6, 5.3, wh)
    for k, c in enumerate(((60, 110, 190), (206, 60, 56), (206, 60, 56), (40, 130, 84), (236, 236, 236), (190, 60, 70))):
        a = f(8 + 9 * k, 12.6, 1.2); b = f(8 + 9 * k, 18.6, 5); m.rod(a, b, 0.18, 0.18, sh, False); t = f(8 + 9 * k, 15.2, 2.8); m.face([b, t, (t[0], t[1], t[2] - 3), (b[0], b[1], b[2] - 3.6)], c); m.face([(b[0], b[1], b[2] - 3.6), (t[0], t[1], t[2] - 3), t, b], c)
    m.best((-1, -0.6), (-68, 10), 76, 64)


TRAV, TRAV2 = (232, 224, 208), (206, 196, 178)                                                                # Lincoln Center's travertine


@nyc('Metropolitan Opera House', -73.98472, 40.77284, -29)                                                    # the arches face the plaza and Columbus Avenue, at u = 70
def metopera(m):
    wh, sh, gl, gold, br, rf = TRAV, TRAV2, (112, 100, 82), (206, 158, 88), (92, 76, 56), (190, 186, 176)
    W, H, w = 26, 29.2, 10.12                                                                                  # half the front, its height, one arch to the next
    outer = sbox(-W, 0, W, H).difference(sbox(W - 2, H - 2, W, H)).difference(sbox(-W, H - 2, -W + 2, H)).union(Point(W - 2, H - 2).buffer(2)).union(Point(-W + 2, H - 2).buffer(2))
    g = outer
    for k in range(-2, 3): g = g.difference(arched(k * w, w - 1.2, -1, H - 1.2, n=18))
    m.cut(g, 60, 70, wh, (242, 236, 222), 'u'); m.foot.append(rect(60, 70, -W, W))
    F = ((60.4, -W), (60.4, W)); m.box(56, 60.2, -W + 0.6, W - 0.6, 0, H - 1, gl)                              # the glass wall five storeys high, its bronze bars, the lobby lit behind it
    for k in range(-2, 3):
        c = W + k * w; m.arch(*F, c, w - 1.4, 0.3, H - 1.3, gl, 0.05, n=16)
        for x in (-3, -1, 1, 3): m.panel(*F, c + x - 0.09, c + x + 0.09, 0.3, 25.4, br, 0.3)
        for z in (4.6, 8.4, 12.2, 16, 19.8, 23.6): m.panel(*F, c - 4.3, c + 4.3, z, z + 0.24, br, 0.3)
        for i, z in enumerate((5.2, 9, 12.8, 16.6, 20.4)): m.panel(*F, c - 2.8 + (i % 2) * 2, c - 1.2 + (i % 2) * 2, z, z + 2.8, gold, 0.2); m.panel(*F, c + 1.2, c + 2.8, z, z + 2.8, gold, 0.2) if i % 2 == 0 else None
    for c, p in ((W - w, ((176, 66, 56), (206, 152, 78))), (W + w, ((206, 162, 82), (172, 74, 62)))):          # Chagall's two murals, either side of the middle
        m.panel(*F, c - 3.4, c + 3.4, 9, 20, p[0], 0.4); d, f = m._on(*F); m.face([f(c + 2 * math.cos(math.pi * i / 6), 14.8 + 3.4 * math.sin(math.pi * i / 6), 0.5) for i in range(12)], p[1])
    m.box(60.2, 66, -W + 1, W - 1, 4.2, 4.7, wh)                                                               # the terrace inside the arcade
    b = m.box(-68, 60, -W, W, 0, 28.4, wh, rf)
    for v, p, q in ((-W, (-68, -W), (60, -W)), (W, (60, W), (-68, W))):                                         # the long sides, all upright fins
        for k in range(42): s = 1.5 + 3 * k; m.panel(p, q, s, s + 1.1, 1, 27.4, (112, 110, 106), 0.12); m.panel(p, q, s - 0.35, s, 0, 28.4, wh, 0.6)
    m.windows((-68, W), (-68, -W), (3, 8, 13, 18), 2.4, 3, 4.6, gl); m.cornice(b, 27.6, 1, 0.5, sh)
    m.box(-50, -6, -18.5, 18.5, 28.4, 39.2, sh, rf); [m.box(u, u + 2.4, -16, 16, 39.2, 40.2, wh, rf) for u in (-30, -22, -14)]
    for a in ((44, 47, -6, 6), (12, 17, 18, 22), (56, 59, 10, 14), (56, 59, -10, -6), (30, 34, -20, -16)): m.box(*a, 28.4, 30.4, sh, rf)
    m.best((1, 0.32), (52, 0), 74, 66)


def lincoln_hall(m, L, inner, height, fly=None):
    """The part the two halls share: a flat roof on a tall colonnade, a glass box within, the auditorium above."""
    m.box(-30.5, 30.5, -L, L, 19.6, 21.7, TRAV, (198, 194, 184)); m.box(*inner, 21.7, height, TRAV2, (190, 186, 178))
    if fly: m.box(*fly, height, 33.4, TRAV2, (190, 186, 178))
    m.box(-31.5, 31.5, -L - 1, L + 1, 0, 0.4, TRAV2); m.foot.append(rect(-30.5, 30.5, -L, L))


@nyc('David Geffen Hall', -73.983018, 40.772818, -29)                                                         # the plaza is at v = -41, Columbus Avenue at u = 30
def geffen(m):
    gl, br, gold = (98, 110, 118), (70, 66, 62), (190, 156, 100); L = 41
    lincoln_hall(m, L, (-22.5, 23, -22, 34.5), 26.8)
    b = m.box(-25, 25, -L + 5.5, L - 5.5, 0, 19.6, gl); m.box(-29.2, 29.2, -L + 1.3, L - 1.3, 5.6, 6.5, TRAV, TRAV2)
    for p, q in zip(b, b[1:] + b[:1]):
        d = math.dist(p, q); n = round(d / 2.1); [m.panel(p, q, d * i / n - 0.08, d * i / n + 0.08, 0.4, 19.6, br, 0.12) for i in range(1, n)]; [m.panel(p, q, 0, d, z, z + 0.3, br, 0.12) for z in (11, 15.4)]; m.panel(p, q, 1, d - 1, 6.9, 10.6, gold, 0.06)
    pts = [(-29.4 + 58.8 * i / 9, s * (L - 1.1)) for i in range(10) for s in (-1, 1)] + [(s * 29.4, -L + 1.1 + (2 * L - 2.2) * i / 13) for i in range(1, 13) for s in (-1, 1)]
    for u, v in pts:                                                                                           # 44 tapering piers, ten by fourteen, spreading a little as they meet the roof
        for a, z0, c, z1 in ((0.5, 0.4, 0.7, 13), (0.7, 13, 0.75, 18), (0.75, 18, 1.1, 19.6)): m.loft(rect(u - a, u + a, v - a, v + a), z0, rect(u - c, u + c, v - c, v + c), z1, TRAV)
    m.best((0.62, -1), (0, -12), 78, 66)


@nyc('David H. Koch Theater', -73.983768, 40.771793, -29)                                                     # its front is on the plaza, at v = 42
def koch(m):
    gl, br, gold, dk = (92, 96, 100), (84, 70, 52), (204, 160, 88), (70, 68, 66); L = 41.8
    lincoln_hall(m, L, (-23, 23, -33, 27), 26.9, (-13, 13, -40, -18))
    b = m.box(-29.6, 29.6, -L + 0.9, L - 7, 0, 19.6, TRAV)
    for k in range(9): s = -26.4 + 6.6 * k; [m.panel(p, q, 4 + 7.6 * k, 4.3 + 7.6 * k, 0.4, 19.6, TRAV2, 0.05) for p, q in (((29.6, -L + 0.9), (29.6, L - 7)), ((-29.6, L - 7), (-29.6, -L + 0.9)))]
    for z in (6.2, 13): m.cornice(b, z, 0.3, 0.12, TRAV2)
    m.windows((29.6, -L + 0.9), (29.6, L - 7), (0.8,), 3, 4, 9, dk); F = ((26.4, L - 7), (-26.4, L - 7)); m.panel(*F, 0, 52.8, 0.5, 5.6, dk, 0.1); m.panel(*F, 0, 52.8, 7, 19.4, gl, 0.1); m.panel(*F, 1, 51.8, 7.2, 17.4, gold, 0.18)
    for i in range(1, 22): m.panel(*F, 2.4 * i - 0.1, 2.4 * i + 0.1, 0.5, 19.4, br, 0.32)
    for z in (10.2, 13.4, 16.6): m.panel(*F, 0, 52.8, z, z + 0.25, br, 0.32)
    m.box(-29.6, 29.6, L - 7, L - 1.6, 5.7, 6.7, TRAV); m.box(-29.6, 29.6, L - 1.9, L - 1.7, 6.7, 7.8, br)     # the balcony over the plaza
    for k in range(8):                                                                                         # the columns stand in pairs
        c = -28.2 + 56.4 * k / 7
        for x in (-1.3, 1.3): u = min(max(c + x, -29.7), 29.7); m.box(u - 0.55, u + 0.55, L - 1.7, L - 0.5, 0, 19.6, TRAV)
    m.best((0.62, 1), (0, 12), 78, 66)


@nyc('Cooper Union', -73.99052, 40.72937, -29)                                                                # the front on Cooper Square and 7th Street is at v = -28, Astor Place is north, Third Avenue at u = 21
def cooper(m):
    bs, sh, lt, win, iron, rf, sky = (140, 132, 120), (116, 109, 99), (162, 153, 140), (86, 100, 114), (112, 96, 84), (158, 152, 144), (148, 166, 178)
    X = lambda p: (p[0] - 2.6, p[1] - 10.2)
    g = [X(p) for p in ((-5.4, -18), (23.6, -18), (23.6, 42.6), (8, 39.6), (-13.4, 34.4), (-20.2, 29.6))]; m.foot.append(g); m.loft(g, 0, g, 26.4, bs); m.cap(g, 26.4, rf)
    S1 = ((g[0]), (g[1]))
    for z, h, o, c in ((9.4, 0.9, 0.6, lt), (22.3, 0.6, 0.5, lt), (25.2, 1.2, 1.2, sh)): m.cornice(g, z, h, o, c)
    def front(p, q, n, corner=0.8):
        """Arcade, then a tall order of piers with a square window under an arched one in each bay, as on the Cooper Square end."""
        d = math.dist(p, q); w = (d - 2 * corner) / n
        for k in range(n):
            s = corner + w * (k + 0.5); a = min(w - 1.3, 4.9)
            m.arch(p, q, s, a + 1.1, 0.2, 9.1, lt, 0.3, n=12); m.arch(p, q, s, a + 0.2, 0.2, 8.6, (44, 44, 50), 0.45, n=12); m.panel(p, q, s - 0.35, s + 0.35, 8.2, 9.3, lt, 0.7)
            m.panel(p, q, s - a / 2, s + a / 2, 11.6, 15, win, 0.3); m.arch(p, q, s, a + 0.8, 16, 22.1, lt, 0.3, n=12); m.arch(p, q, s, a, 16, 21.6, win, 0.45, n=12)
            for x in (-a / 6, a / 6): m.panel(p, q, s + x - 0.12, s + x + 0.12, 11.6, 15, sh, 0.5); m.panel(p, q, s + x - 0.12, s + x + 0.12, 16, 21.1, sh, 0.6)
        for k in range(n + 1):
            s = corner + w * k; m.panel(p, q, max(0, s - 0.55), min(d, s + 0.55), 10.3, 22.3, lt, 0.7); m.panel(p, q, max(0, s - 0.45), min(d, s + 0.45), 0, 9.4, bs, 0.6); m.panel(p, q, max(0, s - 0.7), min(d, s + 0.7), 5.4, 6.4, sh, 0.75)
    front(*S1, 5); front(g[1], g[2], 11); front(g[2], g[3], 3); front(g[3], g[4], 4); front(g[5], g[0], 9)
    d, f = m._on(*S1); m.panel(*S1, 5.6, d - 5.6, 9.3, 11, bs, 0.9); [m.panel(*S1, 14.5 + 1.25 * (x - 5.5) - 0.4, 14.5 + 1.25 * (x - 5.5) + 0.4, 9.6, 10.7, (206, 200, 188), 1.05) for x in [1.0 * i for i in range(6)] + [7.0 + i for i in range(5)]]; [m.panel(*S1, 6.6 + 0.8 * i, 7.1 + 0.8 * i, 23.4, 24.5, (84, 78, 70), 0.12) for i in range(20) if i not in (2, 10, 14)]                  # TO SCIENCE AND ART
    # above the cornice: the attic at the south end, the strip along Third Avenue, and the saw-tooth studio skylights
    A = [X(p) for p in ((-4, -16.6), (22.4, -16.6), (22.4, -6), (-7.4, -6))]; m.loft(A, 26.4, A, 33.6, bs); m.cap(A, 33.6, rf); m.cornice(A, 32.8, 0.8, 0.5, sh); m.windows(A[0], A[1], (28,), 2.2, 3.4, 4.6, win, arched=True)
    r = m.box(11 - 2.6, 22.6 - 2.6, -16.2, 31, 26.4, 33.4, bs, rf); m.cornice(r, 32.6, 0.8, 0.4, sh); m.windows(r[1], r[2], (28,), 2.2, 3.4, 4.6, win, arched=True)
    for v in (-5.6, 9.2, 24):                                                                                  # three saw-teeth
        t = lambda y: -8.6 - (y + 5.6) * 0.31; y1 = min(v + 12.6, 33); a, b, c, e = X((t(v), v)), X((11, v)), X((11, y1)), X((t(y1) if v < 20 else -12, y1)); lo, hi = 28, 32.6
        m.face([(*a, lo), (*b, lo), (*c, hi), (*e, hi)] if v > -6 else [(*a, lo), (*b, lo), (*c, hi), (*e, hi)], sky); m.face([(*e, 26.4), (*e, hi), (*c, hi), (*c, 26.4)], bs); m.face([(*a, 26.4), (*a, lo), (*e, hi), (*e, 26.4)], bs); m.face([(*a, 26.4), (*b, 26.4), (*b, lo), (*a, lo)], bs)
    u, v = X((0, -11)); m.rev(u, v, [(2.9, 33.6, sh), (2.9, 41, sh), (3.2, 41, lt), (3.2, 42.2, lt)], 16); m.box(*[X((4, 0))[0], X((14, 0))[0], X((0, -11.6))[1], X((0, -4))[1]], 33.6, 40, bs, rf)      # the round lift shaft Cooper built before there was a lift for it
    m.box(X((14, 0))[0], X((18, 0))[0], X((0, 6))[1], X((0, 26))[1], 33.4, 38, sh, rf)
    m.best((-0.42, -1), (0, -14), 0, 62)


@nyc('Morgan Library', -73.98140, 40.74920, -29)                                                              # the library's own front is on 36th Street, at v = -26 and u = 13 to 46; Madison Avenue is at u = -26
def morgan(m):
    mb, sh, lt, win, br, br2, rf, gl, st, cop = (230, 226, 216), (204, 198, 186), (242, 239, 231), (70, 84, 80), (150, 116, 96), (126, 96, 80), (180, 178, 170), (150, 172, 182), (196, 184, 172), (96, 134, 118)
    # J. P. Morgan's library of 1906: a marble box with an arched porch let into the middle
    c, D = 29.5, -26; dk = (150, 145, 135)
    b = m.box(13, 46, -24.2, -6, 0, 10.4, mb, rf); W = 6.9                                                     # W: half the middle block
    g = sbox(-W, 0, W, 11.6).difference(sbox(-4.9, 1.2, 4.9, 6.6)).difference(arched(0, 4.4, 1.2, 10, n=6))
    m.cut(Polygon([(c + x, z) for x, z in g.exterior.coords], [[(c + x, z) for x, z in h.coords] for h in g.interiors]), D - 0.6, D + 0.6, mb, lt)
    for x0, x1 in ((-W, -4.9), (4.9, W)): m.box(c + x0, c + x1, D + 0.6, -24, 0, 11.6, mb, rf)
    m.box(c - W, c + W, D + 0.6, -9, 10.4, 11.6, mb, rf); m.box(c - W, c + W, D - 0.6, -24, 0, 1.2, lt)
    F = ((c - 4.9, -24.2), (c + 4.9, -24.2)); m.panel(*F, 0, 9.8, 1.2, 10.4, dk, 0.1); m.panel(*F, 3.4, 6.4, 1.2, 6.1, lt, 0.2); m.panel(*F, 4, 5.8, 1.2, 5.3, (50, 56, 50), 0.3)          # the bronze doors at the back of the porch
    for x in (-2.6, 2.6): m.column(c + x, D, 0.5, 1.2, 6.6, lt, 10)
    for x0, x1 in ((-4.9, -3.1), (3.1, 4.9)): m.box(c + x0, c + x1, D - 0.4, D - 0.1, 1.2, 2.1, lt)
    for sgn, p, r in ((-1, (13, -24.2), (c - W, -24.2)), (1, (c + W, -24.2), (46, -24.2))):                    # a plain wing on each side: a bronze window by the middle block, a niche towards the end
        w = r[0] - p[0]; at = (lambda x: x) if sgn > 0 else (lambda x: w - x); m.panel(p, r, at(1.2) - 0.55, at(1.2) + 0.55, 2.4, 5.3, win, 0.1); m.arch(p, r, at(7), 1.9, 2, 5.8, sh, 0.1, n=8); m.panel(p, r, 0.9, w - 0.9, 7.9, 9.1, sh, 0.1); m.panel(p, r, 0, w, 6.7, 7.2, lt, 0.25)
    G = ((c - W, D - 0.6), (c + W, D - 0.6)); [m.disc_on(*G, W + x, 8.5, 0.8, sh, 0.12, 8) for x in (-3.7, 3.7)]; m.panel(*G, 0, W - 2.4, 6.7, 7.2, lt, 0.3); m.panel(*G, W + 2.4, 2 * W, 6.7, 7.2, lt, 0.3)
    m.cornice(b, 9.5, 0.9, 0.5, lt); r = rect(c - W, c + W, D - 0.6, -9); m.cornice(r, 10.7, 0.9, 0.55, lt); m.box(c - 4, c + 4, D + 1, -20, 11.6, 13, mb, rf)
    for k in range(4): m.box(c - 10 + 0.4 * k, c + 10 - 0.4 * k, -31 + 0.7 * k, D - 0.5, 0, 0.3 * (k + 1), lt)
    for x0, x1 in ((13, c - 2), (c + 2, 46)):
        for z0, z1 in ((0.5, 0.65), (1.0, 1.1), (1.55, 1.7)): m.box(x0, x1, -31.6, -31.45, z0, z1, cop)
        n = 12; [m.box(x0 + (x1 - x0) * i / n - 0.06, x0 + (x1 - x0) * i / n + 0.06, -31.6, -31.45, 0.1, 1.7, cop) for i in range(1, n)]; [m.box(u - 0.3, u + 0.3, -31.9, -31.2, 0, 2.1, sh) for u in (x0, x1)]
    m.box(13, 46, -31, -24.2, 0, 0.12, GRASS)
    # the annex of 1928 on the Madison Avenue corner, and the glass court of 2006 between them and the old brownstone
    a = m.box(-26, 2.6, -30, -9, 0, 11.4, mb, rf); m.cornice(a, 10.4, 1, 0.5, lt); m.box(-22, -1, -27, -12, 11.4, 12.6, mb, rf); m.windows((-26, -30), (2.6, -30), (2.4,), 1.6, 4.6, 5.4, win); m.windows((-26, -9), (-26, -30), (2.4,), 1.6, 4.6, 5.4, win)
    k = m.box(-20, 23, -5, 8.6, 0, 16.2, gl, (206, 210, 210)); m.box(2.6, 27, -15, -5, 0, 7.8, gl, (206, 210, 210))
    for p, q in zip(k, k[1:] + k[:1]): d = math.dist(p, q); n = round(d / 2.6); [m.panel(p, q, d * i / n - 0.12, d * i / n + 0.12, 0, 16.2, st, 0.15) for i in range(n + 1)]; m.panel(p, q, 0, d, 14.8, 16.2, st, 0.2)
    m.box(4, 11, 9, 17, 0, 23.6, st, rf)
    h = m.box(-25, 13, 9, 28, 0, 17.6, br, rf); m.box(13, 23, 9, 26, 0, 17.6, br, rf); m.cornice(h, 16.6, 1, 0.8, br2); m.allround(h, (2, 6.8, 11.6), 1.5, 2.9, 3.6, win, margin=1.6); m.windows((23, 26), (13, 26), (2, 6.8, 11.6), 1.5, 2.9, 3.6, win); m.hip(-23.6, 11.6, 10.4, 26.6, 17.6, 19.4, rf, 4)
    m.best((-0.85, -1.2), (24, -20), 42, 40)


@tower('Four World Trade Center', -74.01196, 40.7103, -29)                                                    # a parallelogram to the 218 m terrace, a trapezoid above it; the memorial is at -u, Church Street at +u. Its glass is js/meshes.js, pattern 9
def wtc4(m):
    gl, gl2, rf, stl, dk, gran = (166, 192, 208), (118, 146, 164), (158, 162, 164), (184, 190, 194), (70, 74, 78), (40, 42, 46)
    base = [(-48, 26), (-35.2, -31.7), (26.6, -31.7), (14.2, 26)]                                              # below 45 m the corners are whole
    low = [(-48, 26), (-36.6, -26), (-31.8, -26), (-30.2, -31.7), (26.6, -31.7), (16, 20.4), (10.6, 20.4), (10.6, 26)]; up = [(-17, 26), (-35.4, -26), (-31.8, -26), (-30.2, -31.7), (26.6, -31.7), (16, 20.4), (10.6, 20.4), (10.6, 26)]
    def tub(ring, z0, roof, z1, col):
        """Glass walls that rise past the roof as a parapet."""
        r = ccw(ring); n = [min(list(Polygon(r).buffer(-0.9, join_style=2).exterior.coords)[:-1], key=lambda q: math.dist(p, q)) for p in r]
        m.loft(r, z0, r, z1, col); m.cap(n, roof, rf); m.loft(n[::-1], roof, n[::-1], z1, stl)
        for a, b, c, d in zip(r, r[1:] + r[:1], n[1:] + n[:1], n): m.face([(*a, z1), (*b, z1), (*c, z1), (*d, z1)], stl)
    m.prism(base, 14.3, 45, gl, rf); tub(low, 45, 217.4, 219, gl); tub(up, 217.4, 293, 298, gl)
    for r, z0, z1 in ((low, 45, 217.4), (up, 219, 298)):
        r = ccw(r)
        for p, q in zip(r, r[1:] + r[:1]):
            if math.dist(p, q) < 8: m.panel(p, q, 0, math.dist(p, q), z0, z1, gl2, 0.12)                       # the notched corners, darker
    m.box(-7, 8, -27, 12, 293, 297.6, stl, rf); m.box(-24, -11, -24, 6, 293, 295.4, stl, rf)                    # plant on the roof, below the parapet
    # the lobby, 14 m high, open to the memorial: clear glass, dark stone inside
    m.prism([(-47.6, 25.6), (-34.9, -31.3), (26.4, -31.3), (14, 25.6)], 0, 14.3, dk)
    W = ((-47.6, 25.6), (-34.9, -31.3)); L = math.dist(*W); m.panel(*W, 0.6, L - 0.6, 0.3, 13.6, (86, 104, 118), 0.1); m.panel(*W, 14, L - 14, 0.3, 9.4, gran, 0.2)
    for i in range(20): s = 0.6 + (L - 1.2) * i / 19; m.panel(*W, s - 0.1, s + 0.1, 0.3, 13.6, stl, 0.35)
    m.panel(*W, L * 0.42, L * 0.58, 0.3, 3.4, (150, 170, 182), 0.45); m.panel(*W, 0, L, 13.6, 14.4, stl, 0.5)
    X = ((-34.9, -31.3), (26.4, -31.3)); m.panel(*X, 0.6, 60.7, 0.3, 13.6, (86, 104, 118), 0.1); [m.panel(*X, 0.6 + 60 * i / 20 - 0.1, 0.6 + 60 * i / 20 + 0.1, 0.3, 13.6, stl, 0.35) for i in range(21)]; m.panel(*X, 0, 61.3, 13.6, 14.4, stl, 0.5)
    # the shops along Church and Dey Streets: three floors behind steel fins, clear glass at the pavement and in the middle
    m.prism([(-36, 32), (-36, 20), (10, -31.5), (38, -31.5), (38, 32)], 0, 23, stl, rf); m.prism([(-46, 35.5), (-46, 24), (-36, 24), (-36, 32), (43, 32), (43, 35.5)], 5.2, 6, stl, rf)
    for p, q in (((38, -31.5), (38, 32)), ((38, 32), (-36, 32))):
        L = math.dist(p, q); m.panel(p, q, 0.5, L - 0.5, 0.3, 5, (86, 104, 118), 0.12); m.panel(p, q, 0.5, L - 0.5, 6.4, 22, (112, 130, 142), 0.12); m.panel(p, q, L * 0.38, L * 0.62, 0.3, 22, (66, 84, 98), 0.2)
        for z in (5, 10.8, 16.4, 22): m.panel(p, q, 0, L, z, z + 0.7, stl, 0.45)
        for i in range(int(L // 1.52) + 1):
            s = 0.3 + 1.52 * i
            if not L * 0.38 < s < L * 0.62: m.panel(p, q, s - 0.16, s + 0.16, 5.7, 22, (206, 211, 214), 0.6)
    m.best((-1, 0.3), (0, 0), 290, 66)


@nyc('Chelsea Market', -74.00605, 40.74245, -29)                                                              # Ninth Avenue is at u = 117, Tenth at -128; 15th Street at v = -22.5, 16th at 43
def chelsea(m):
    br, br2, tr, rf, win, brz, dk = (136, 90, 78), (108, 70, 62), (216, 202, 172), (148, 142, 136), (66, 76, 88), (104, 152, 142), (44, 46, 52)
    S, N = -22.5, 43
    def front(p, q, H, bay=6.1, z0=7.6, floor=4.4, attic=False, col=br2):
        """Factory walls: brick piers, a wide window in each bay, a light belt over the shops and a light top."""
        L = math.dist(p, q); n = max(1, round(L / bay)); w = L / n; top = H - (4.6 if attic else 1.4)
        for i in range(n):
            c = w * (i + 0.5); m.panel(p, q, c - w * 0.33, c + w * 0.33, 0.6, 5.2, win, 0.06); z = z0
            while z + 2.7 < top: m.panel(p, q, c - w * 0.32, c + w * 0.32, z, z + 2.6, win, 0.06); m.panel(p, q, c - 0.12, c + 0.12, z, z + 2.6, col, 0.12); z += floor
            if attic: [m.panel(p, q, c + x - 0.55, c + x + 0.55, H - 3.2, H - 1.8, win, 0.06) for x in (-1.6, 0, 1.6)]
        for i in range(n + 1): m.panel(p, q, max(0, w * i - 0.55), min(L, w * i + 0.55), 6.6, H, br, 0.4)
        m.panel(p, q, 0, L, 5.9, 6.6, tr, 0.45); m.panel(p, q, 0, L, H - 0.8, H, tr, 0.5)
        if attic: m.panel(p, q, 0, L, H - 4.6, H - 3.9, tr, 0.5)
    # the old bakery buildings, as the scan has their roofs, round a narrow yard
    m.box(-128, -112, 14.5, N, 0, 28, br, rf); m.box(-112, -66, S, N, 0, 32, br, rf)
    m.box(-66, 3, 13, 34.5, 0, 37.8, br, rf); m.box(-66, 3, 34.5, N, 0, 35, br, rf); m.box(-66, 4, S, 3, 0, 27.4, br, rf); m.box(-62, -52, -12, 2, 27.4, 37, br2, rf); m.box(-66, 3, 3, 13, 0, 6.6, br2, rf)
    m.box(4, 85, S, 8, 0, 32.2, br, rf); m.box(3, 47, 8, N, 0, 31.8, br, rf); m.box(47, 80, 8, N, 0, 28, br, rf); m.box(80, 117, 12.6, 29, 0, 14.6, br, rf); m.box(80, 100, 29, N, 0, 8, br, rf); m.box(100, 117, 29, N, 0, 11.8, br, rf)
    m.box(14, 26, -16, -10, 32.2, 37.2, br2, rf); m.box(-100, -92, 18, 30, 32, 36.8, br2, rf)
    front((-112, S), (-66, S), 32); front((-66, S), (4, S), 27.4); front((4, S), (85.5, S), 32.2); front((-66, N), (-112, N), 32); front((3, N), (-66, N), 35); front((47, N), (3, N), 31.8); front((80, N), (47, N), 28)
    front((117, 12.6), (117, 29), 14.6); front((117, 29), (117, N), 11.8)
    # the High Line goes through the Tenth Avenue end, above the street floor
    m.box(-128, -112, S, 14.5, 0, 6.4, br, rf); m.box(-128, -112, S, 14.5, 14.2, 28, br, rf); m.box(-128, -125.5, S, 14.5, 6.4, 14.2, br); m.box(-128, -112, 14.4, 14.6, 6.4, 14.2, dk); m.box(-125.5, -112.2, S, 14.4, 6.4, 7.4, (150, 156, 140))
    front((-128, N), (-128, S), 28); m.panel((-112, N), (-128, N), 0.4, 13.6, 6.6, 14.2, dk, 0.55); m.panel((-112, N), (-128, N), 0, 16, 26.6, 28, tr, 0.4); m.panel((-128, S), (-112, S), 0, 16, 26.6, 28, tr, 0.4); m.panel((-128, S), (-112, S), 0, 16, 14.2, 15, tr, 0.4)
    for z in (16.4, 20.8): [m.panel(p, q, s - 1.8, s + 1.8, z, z + 2.6, win, 0.06) for p, q in (((-128, S), (-112, S)), ((-112, N), (-128, N))) for s in (2.8, 8, 13.2)]
    m.box(-57, -52, -38.5, S, 16, 21, (112, 128, 126), rf)                                                    # the bridge over 15th Street
    # the block on Ninth Avenue, with its corner tower
    m.box(85.5, 117, S, 12.6, 0, 40.4, br, rf); T = 110.2; V = S + 6.8
    front((85.5, S), (T, S), 40.4, attic=True); front((85.5, 12.6), (85.5, S), 40.4, z0=34, attic=True); front((117, 12.6), (85.5, 12.6), 40.4, z0=16.4, attic=True)
    F = ((117, V), (117, 12.6)); L = 12.6 - V; n = 5; w = L / n; front(*F, 40.4, bay=w, attic=True)
    for k in range(6):                                                                                         # bands of patinated brass bulging out over every other bay, staggered floor by floor
        for i in range(n):
            if (i + k) % 2: continue
            z, K = 10.3 + 4.4 * k, 6; a, b_ = max(V, V + w * (i - 0.3)), min(12.6, V + w * (i + 1.3)); o = [(a + (b_ - a) * h / K, 117.45 + 1.15 * math.sin(math.pi * h / K)) for h in range(K + 1)]
            for (v0, e0), (v1, e1) in zip(o, o[1:]): m.face([(e0, v0, z), (e1, v1, z), (e1, v1, z + 1.9), (e0, v0, z + 1.9)], brz)
            m.cap(ccw([(e, v) for v, e in o]), z + 1.9, brz); m.cap(ccw([(e, v) for v, e in o]), z, (78, 116, 108))
    t = m.box(T, 117.7, S - 0.7, V, 0, 43.6, br, rf); m.cornice(t, 42.6, 1.1, 1.3, tr); m.cornice(t, 5.9, 1.2, 0.5, tr); m.box(T + 0.6, 117.1, S - 0.1, V - 0.6, 43.7, 44.6, tr, rf)
    for p, q in ((t[0], t[1]), (t[1], t[2])):
        L = math.dist(p, q); c = L / 2; m.arch(p, q, c, 2.8, 0.2, 5, dk, 0.1)
        for z in (20.8, 25.2, 29.6, 34): m.panel(p, q, c - 1.7, c + 1.7, z, z + 2.6, win, 0.08)
        for x in (-0.95, 0, 0.95): m.panel(p, q, c + x - 0.28, c + x + 0.28, 38.2, 41.2, win, 0.08)
        for x in (-2.6, 2.6): m.panel(p, q, c + x - 0.18, c + x + 0.18, 7.1, 41.8, tr, 0.15)
        m.panel(p, q, c - 1.8, c + 1.8, 8.4, 18.6, dk, 0.2); m.panel(p, q, c - 1.2, c + 1.2, 11, 11.7, (226, 222, 212), 0.26); m.panel(p, q, c - 1.2, c + 1.2, 13.2, 15, (226, 222, 212), 0.26)          # the banner
    m.rod((114, S + 2.6, 44.6), (114, S + 2.6, 52), 0.22, 0.22, (170, 170, 172)); m.box(114, 116.4, S + 2.55, S + 2.65, 50.2, 51.7, (176, 62, 60))
    m.box(117, 121.8, V + 1, 12, 5, 5.35, dk); [m.rod((117.3, v, 8.6), (121.4, v, 5.3), 0.12, 0.12, dk) for v in (V + 2.5, V + 10, V + 18, 10.5)]                    # the steel canopy
    m.best((1, -0.95), (100, -8), 84, 62)


@nyc('Grand Central Terminal', -73.977234, 40.752722, -29)                                                    # the city's own shape, dressed: 42nd Street is at -v, Vanderbilt Avenue at -u
def grandcentral(m):
    m.city()
    st, sh, lt, win, br, dk, gr = (226, 214, 190), (188, 174, 148), (238, 228, 206), (92, 88, 80), (132, 108, 74), (58, 60, 64), (150, 148, 142)
    F = ((-43, -44), (43, -44)); C = 43                                                                        # the front wall; C: its middle
    # three great arches between pairs of columns, plain corners
    for c in (-20.4, 0, 20.4):
        s = C + c; m.arch(*F, s, 11.6, 8.6, 27, lt, 0.35, n=18); m.arch(*F, s, 9.6, 8.6, 25.8, win, 0.5, n=18)
        for x in (-3.2, -1.6, 0, 1.6, 3.2): m.panel(*F, s + x - 0.1, s + x + 0.1, 8.6, 21 + math.sqrt(max(0, 4.7 ** 2 - x * x)), br, 0.65)
        for k in range(7): m.panel(*F, s - 4.7, s + 4.7, 10.4 + 1.8 * k, 10.55 + 1.8 * k, br, 0.62)
        m.panel(*F, s - 0.7, s + 0.7, 25.4, 27.6, lt, 0.9)
    for u in (-28.8, -26.6, -14.2, -12, -8.4, -6.2, 6.2, 8.4, 12, 14.2, 26.6, 28.8): m.column(u, -44.7, 0.85, 8.6, 27.6, lt, 12)
    for u in (-10.2, 10.2): m.panel(*F, C + u - 0.75, C + u + 0.75, 9.4, 15, win, 0.3); m.panel(*F, C + u - 0.75, C + u + 0.75, 17.6, 22.6, win, 0.3)              # the narrow bays between
    m.box(-43.4, 43.4, -45, -43.9, 6.4, 8.6, sh); m.box(-30.4, 30.4, -46, -43.9, 6.4, 8.6, st, lt)
    # frieze, cornice and attic run round the front block and down both sides
    R = [(-43, -44), (43, -44), (43, -23.9), (45.6, -23.9), (45.6, 43), (-45.6, 43), (-45.6, -23.9), (-43, -23.9)]
    for p, q in zip(R, R[1:] + R[:1]):
        if p[1] == q[1] == 43: continue                                                                        # (the north side meets the building behind)
        n = (q[1] - p[1], p[0] - q[0]); L = math.dist(p, q); n = (n[0] / L, n[1] / L); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        def course(z0, z1, o, col):
            e = o if (p, q) != ((45.6, -23.9), (45.6, 43)) and (p, q) != ((-45.6, 43), (-45.6, -23.9)) else 0; a = (p[0] - d[0] * (e or 0), p[1] - d[1] * (e or 0)); b = (q[0] + d[0] * (e or 0), q[1] + d[1] * (e or 0))
            if (p, q) in (((43, -23.9), (45.6, -23.9)), ((-45.6, -23.9), (-43, -23.9))): a, b = p, q
            m.prism([a, b, (b[0] + n[0] * o, b[1] + n[1] * o), (a[0] + n[0] * o, a[1] + n[1] * o)], z0, z1, col)
        course(27.8, 28.6, 0.7, lt); course(30.2, 31, 1.5, sh); course(31, 31.9, 2.6, lt); course(35.2, 36.2, 0.6, lt)
    for u in (-35.6, 35.6):                                                                                    # the carved shields over the corners
        m.box(u - 2.8, u + 2.8, -45.2, -43.6, 32, 37, st); G = ((-43, -45.2), (43, -45.2)); m.arch(*G, C + u, 6.4, 36, 39.4, lt, 0.1); m.box(u - 2.6, u + 2.6, -45.2, -43.4, 37, 38.4, st); m.disc_on(*G, C + u, 35, 1.9, sh, 0.25, 12); m.disc_on(*G, C + u, 35, 1.2, lt, 0.4, 10)
    # the clock, and Mercury between Minerva and Hercules
    G = ((-43, -44.6), (43, -44.6)); m.box(-10, 10, -45.6, -43, 31.9, 35.4, st, lt); m.disc_on(*G, C, 38.4, 3, lt, 0.5, 20); m.disc_on(*G, C, 38.4, 2.3, (92, 146, 176), 0.8, 20); m.disc_on(*G, C, 38.4, 1.5, (232, 206, 120), 1.0, 16)
    d, f = m._on(*G); m.face([f(C - 0.12, 38.4, 1.2), f(C + 0.12, 38.4, 1.2), f(C + 0.12, 40.2, 1.2), f(C - 0.12, 40.2, 1.2)], dk); m.face([f(C, 38.25, 1.2), f(C + 1.2, 38.8, 1.2), f(C + 1.1, 39, 1.2), f(C, 38.55, 1.2)], dk)
    blob = lambda u, v, z0, z1, r, col=st: m.rev(u, v, [(r * math.sin(math.pi * k / 6) + 0.02, z0 + (z1 - z0) * (1 - math.cos(math.pi * k / 6)) / 2, col) for k in range(7)], 9)
    blob(0, -45, 41, 47.6, 1.5); blob(0, -45, 47.3, 49.2, 0.8, lt); m.rod((0.6, -45, 46.4), (3.2, -45.2, 50.8), 0.7, 0.7, st); m.rod((-0.6, -45, 46.2), (-2.4, -45.4, 43.6), 0.7, 0.7, st); m.rod((-0.7, -45, 43), (-0.7, -45.2, 40.6), 0.9, 0.9, st); blob(1.9, -44.6, 40.6, 44, 1.4, sh)
    for g in (-1, 1): blob(g * 4.9, -45.2, 36.4, 43.2, 1.7); blob(g * 5, -45.3, 42.8, 44.6, 0.8, lt); m.rod((g * 4.6, -45.6, 38), (g * 8.6, -45.8, 36.4), 1.7, 1.7, st); m.rod((g * 5.6, -45.3, 41.8), (g * 7.6, -45.4, 39), 0.8, 0.8, st)
    # the sides: tall windows between flat piers
    for p, q in (((45.6, -23.9), (45.6, 43)), ((-45.6, 43), (-45.6, -23.9))):
        L = 66.9; w = L / 9
        for i in range(9): s = w * (i + 0.5); m.panel(p, q, s - 1.7, s + 1.7, 9.4, 25, win, 0.45); [m.panel(p, q, s - 1.7, s + 1.7, z, z + 0.5, st, 0.6) for z in (14.2, 19.6)]
        for i in range(10): s = w * i; m.panel(p, q, max(0, s - 0.9), min(L, s + 0.9), 7, 27.8, lt, 0.55)
    for p, q in (((43, -44), (43, -23.9)), ((-43, -23.9), (-43, -44))): m.panel(p, q, 8, 12, 9.4, 24, win, 0.35); m.panel(p, q, 8, 12, 16, 16.8, st, 0.5)
    # the roadway that wraps the terminal, 6.4 m up, with shops below it, and its bridge over 42nd Street
    U = sbox(-59, -61, 57, 60).buffer(-9).buffer(9, quad_segs=5).intersection(sbox(-99, -99, 99, 43)); o = [q for q in ccw(list(U.exterior.coords)[:-1])]
    ring = U.difference(sbox(-45.6, -23.9, 45.6, 99)).difference(sbox(-43, -44, 43, 0)); m.prism(ccw(list(ring.exterior.coords)[:-1]), 0, 6.4, gr, (134, 134, 132))
    for p, q in zip(o, o[1:] + o[:1]):
        L = math.dist(p, q)
        if p[1] > 42.9 and q[1] > 42.9: continue
        m.panel(p, q, 0, L, 6.4, 7.6, lt, 0.15); m.panel(q, p, 0, L, 6.4, 7.6, sh, 0.35); m.panel(p, q, 0, L, 5, 5.7, lt, 0.4)
        if L > 20:
            k = round(L / 7.4); w = L / k
            for i in range(k):
                s = w * (i + 0.5)
                if p[1] == q[1] and abs(p[0] + s) < 8: continue
                m.panel(p, q, s - 2.8, s + 2.8, 0.3, 3.7, (236, 208, 150), 0.15); m.panel(p, q, s - 2.9, s + 2.9, 3.7, 4.5, (150, 58, 54), 0.5); [m.panel(p, q, s + x - 0.08, s + x + 0.08, 0.3, 3.7, dk, 0.25) for x in (-1.4, 0, 1.4)]
    [m.prism([(-6.4, a), (7, a), (7, b), (-6.4, b)], z, 6.5, gr, (134, 134, 132)) for a, b, z in ((-91, -88, 0), (-88, -85, 2.6), (-85, -80, 4.2), (-80, -70, 5), (-70, -65, 4.2), (-65, -62, 2.6), (-62, -60.8, 0))]
    for u in (-6.4, 6.6): m.box(u, u + 0.4, -91, -60.9, 6.5, 7.6, (86, 112, 102))
    m.best((-0.5, -1), (-2, -34), 100, 66)


@nyc("St. Patrick's Cathedral", -73.976195, 40.758522, -29)                                                  # the city's own shape, dressed: Fifth Avenue is at -u, 50th Street at -v
def stpatricks(m):
    m.city((206, 200, 188))
    lt, sh, win, br, vo = (222, 216, 204), (168, 162, 150), (62, 66, 80), (122, 92, 62), (104, 100, 96)
    F = ((-52.2, 18.7), (-52, -19.4)); C = 18.7
    def lancets(p, q, s, w, z0, z1, k=2, frame=True):
        """A pointed window: a light frame, dark glass, k - 1 stone bars and a ring in its head."""
        if frame: m.arch(p, q, s, w + 0.9, z0 - 0.3, z1 + 0.6, lt, 0.3, pointed=True)
        m.arch(p, q, s, w, z0, z1, win, 0.42, pointed=True)
        for j in range(1, k): x = s - w / 2 + w * j / k; m.panel(p, q, x - 0.13, x + 0.13, z0, z1 - w * 0.55, lt, 0.52)
        if w > 3: m.disc_on(p, q, s, z1 - w * 0.55, w * 0.2, lt, 0.54, 10); m.disc_on(p, q, s, z1 - w * 0.55, w * 0.13, win, 0.62, 10)
    def gablet(p, q, s, w, z0, z1, off=0.36):
        d, f = m._on(p, q); m.face([f(s - w / 2, z0, off), f(s + w / 2, z0, off), f(s, z1, off)], lt); m.face([f(s - w * 0.3, z0 + 0.3, off + 0.1), f(s + w * 0.3, z0 + 0.3, off + 0.1), f(s, z0 + (z1 - z0) * 0.68, off + 0.1)], sh)
    pin = lambda u, v, r, z0, z1, z2: (m.box(u - r, u + r, v - r, v + r, z0, z1, lt), m.rev(u, v, [(r * 1.5, z1, lt), (0.03, z2, lt)], 4, 0.5))
    # the front: three deep doorways, the rose window, the gable between the towers
    for v, w, z in ((0, 8.4, 14), (11.6, 5.2, 11), (-11.6, 5.2, 11)):
        s = C - v; gablet(*F, s, w + 2.6, z - w * 0.45, z + w * 0.75, 0.3); m.arch(*F, s, w + 0.6, 0.9, z + 0.4, lt, 0.5, pointed=True); m.arch(*F, s, w - 0.6, 0.9, z - 0.4, sh, 0.6, pointed=True); m.arch(*F, s, w - 1.9, 0.9, z - 1.3, vo, 0.7, pointed=True)
        m.panel(*F, s - w * 0.24, s + w * 0.24, 0.9, z * 0.45, br, 0.8); m.panel(*F, s - 0.08, s + 0.08, 0.9, z * 0.45, vo, 0.9)
    for r, c, o in ((5, lt, 0.3), (4.3, win, 0.42)): m.disc_on(*F, C, 30, r, c, o, 24)
    d, f = m._on(*F)
    for k in range(12):
        a = math.pi * k / 6; x, z = math.cos(a), math.sin(a); m.face([f(C + 1.2 * x - 0.13 * z, 30 + 1.2 * z + 0.13 * x, 0.52), f(C + 1.2 * x + 0.13 * z, 30 + 1.2 * z - 0.13 * x, 0.52), f(C + 4.3 * x + 0.13 * z, 30 + 4.3 * z - 0.13 * x, 0.52), f(C + 4.3 * x - 0.13 * z, 30 + 4.3 * z + 0.13 * x, 0.52)], lt)
    m.disc_on(*F, C, 30, 1.3, lt, 0.54, 12); m.disc_on(*F, C, 30, 0.8, win, 0.62, 12)
    for i in range(7): s = C + (i - 3) * 1.6; m.arch(*F, s, 1.1, 20.6, 23.8, win, 0.35, pointed=True)          # the gallery under it
    m.panel(*F, C - 6, C + 6, 19.6, 20.2, lt, 0.5); m.panel(*F, C - 6, C + 6, 36.2, 36.8, lt, 0.5)
    for i in range(5): m.arch(*F, C + (i - 2) * 1.6, 0.9, 37.6, 41.4 - abs(i - 2) * 1.2, win, 0.35, pointed=True)
    # the towers: window, belfry, pinnacles, then the open eight-sided stage and the ribbed spire
    for g in (1, -1):
        v = 11.6 * g; s = C - v; lancets(*F, s, 3.4, 19.5, 31.5)
        for z in (17.4, 34.2, 50.9): m.panel(*F, s - 5, s + 5, z, z + 0.6, lt, 0.5)
        a, b, c0, c1 = -52, -43, 6.5 if g > 0 else -16.9, 16.6 if g > 0 else -6.5
        for p, q in (((a, c1), (a, c0)), ((a, c0), (b, c0)), ((b, c0), (b, c1)), ((b, c1), (a, c1))): lancets(p, q, math.dist(p, q) / 2, 4, 37.4, 49.6)
        for p, q in ((((b, 16.7), (a, 16.7)),) if g > 0 else (((a, -16.9), (b, -16.9)),)): lancets(p, q, 4.5, 3, 23.4, 32)
        for u in (a, b):
            for w in (c0, c1):
                pin(u, w, 0.75, 33, 53.4, 60)
                if u == a: m.box(u - 1.5, u + 1.2, w - 1.05, w + 1.05, 0, 17.4, lt); m.box(u - 1.15, u + 1, w - 0.9, w + 0.9, 17.4, 34.2, lt); [m.face([(u - x, w - y, z), (u - x, w + y, z), (u - x + 0.35, w, z + 2.2)], sh) for x, y, z in ((1.55, 1.05, 15), (1.2, 0.9, 31.8))]
        w = c1 if g > 0 else c0                                                                                # and on the street side, at the back corner
        m.box(b - 1, b + 1, min(w, w + g * 1), max(w, w + g * 1), 0, 34.2, lt)
        cu, cv = -47.7, 11.4 * g + (0 if g > 0 else -0.3)
        for k in range(8):
            t0, t1 = (math.radians(22.5 + 45 * j) for j in (k, k + 1)); P = lambda r, t: (cu + r * math.cos(t), cv + r * math.sin(t))
            m.arch(P(4.7, t0), P(4.7, t1), math.dist(P(4.7, t0), P(4.7, t1)) / 2, 1.7, 53, 61.4, win, 0.25, pointed=True)
            tm = (t0 + t1) / 2; m.rod((*P(4.55, tm), 60), (*P(0.3, tm), 98), (0.5, 0.2), (0.4, 0.2), lt); w0, w1 = P(3.75, tm), P(2.95, tm)
        m.rod((cu, cv, 99), (cu, cv, 102.6), 0.25, 0.25, sh); m.rod((cu, cv - 0.8, 101.4), (cu, cv + 0.8, 101.4), 0.25, 0.25, sh)
    # the sides: a window in every bay, a buttress and pinnacle between
    def side(v, u0, u1, n, w, z0, z1, top, butt=None, k=3):
        p, q = ((u1, v), (u0, v)) if v > 0 else ((u0, v), (u1, v)); L = u1 - u0; b = L / n; g = 1 if v > 0 else -1
        for i in range(n): lancets(p, q, b * (i + 0.5), w, z0, z1, k)
        for i in range(n + 1):
            u = u0 + b * i
            if butt: m.box(u - 0.55, u + 0.55, min(v, v + g * 1.3), max(v, v + g * 1.3), 0, top - 3, lt); pin(u, v + g * 0.3, 0.5, top - 3, top + 1.2, top + butt)
            else: m.panel(p, q, max(0, b * i - 0.4), min(L, b * i + 0.4), 23.4, top, lt, 0.5); pin(u, v, 0.4, top, top + 0.9, top + 3.4)
        m.panel(p, q, 0, L, top - 0.7, top, lt, 0.6)
    for g in (1, -1):
        side(19.1 * g, -43, -9.4, 5, 3.6, 6.4, 16.4, 21.4, 4.6); side(7.7 * g, -42.6, -2.2, 5, 4.2, 25, 34, 35.7)
        side(18.5 * g, 22, 42.4, 3, 3.6, 6.4, 16.4, 20.6, 4.6); side(7.6 * g, 14.4, 35, 3, 4.2, 25, 34, 35.7)
        v = 23.05 * g; p, q = ((21.7, v), (-9.1, v)) if g > 0 else ((-9, v), (21.6, v)); s = p[0] - 6.1 if g > 0 else 6.1 + 9                                    # the transept ends
        lancets(p, q, s, 8, 16.5, 34, 5); gablet(p, q, s, 7.6, 9.6, 15); m.arch(p, q, s, 5, 0.6, 11, lt, 0.45, pointed=True); m.arch(p, q, s, 3.6, 0.6, 9.4, vo, 0.55, pointed=True); m.panel(p, q, s - 1.3, s + 1.3, 0.6, 5, br, 0.65)
        for x in (-11.5, 11.5): lancets(p, q, s + x, 3, 6.4, 16.4)
        for u in (-1.8, 14): pin(u, v, 0.8, 0, 37, 43.5)
        for u in (-9, 21.6): pin(u, v, 0.6, 0, 22, 27)
        [lancets(*(((61.8, 5.4), (50.6, 5.4)) if g > 0 else ((50.6, -5.4), (61.8, -5.4))), s, 2.2, 6.4, 15.4) for s in (2, 5.6, 9.2)]                    # the Lady Chapel
    m.best((-1, -0.5), (-24, -2), 130, 62)


@nyc('New York Public Library', -73.982243, 40.753193, -29)                                                    # the city's own shape, dressed: Fifth Avenue is at +u, Bryant Park at -u
def nypl(m):
    m.city((214, 208, 196))
    lt, st, sh, dk, win, pave = (230, 224, 212), (214, 208, 196), (180, 174, 162), (70, 66, 62), (78, 84, 94), (178, 174, 166)
    # terrace and steps, from the scan
    for v0, v1 in ((-62, -13), (13, 62)): m.box(39.5, 62, v0, v1, 0, 4.4, sh, pave); m.box(61.3, 62, v0, v1, 4.4, 5.3, lt)
    m.box(39.5, 62, -13, 13, 0, 4.4, sh, pave)
    for k in range(6): m.box(62 + 1.3 * k, 63.3 + 1.3 * k, -13, 13, 0, 3.7 - 0.7 * k, lt, pave)
    for k in range(4): m.box(46, 53 - 1.3 * k, -14.4 + 0.4 * k, 14.4 - 0.4 * k, 4.4 + 0.47 * k, 4.87 + 0.47 * k, lt, pave)
    # the portico: three arches, paired columns, attic figures
    F = ((46.5, -14.4), (46.5, 14.6)); C = 14.4
    for v in (-7.5, 0, 7.5):
        s = C + v; m.arch(*F, s, 5.5, 6.3, 16.9, lt, 0.3, n=16); m.arch(*F, s, 4.5, 6.3, 16.3, dk, 0.42, n=16); m.panel(*F, s - 1.1, s + 1.1, 6.3, 10, (112, 84, 58), 0.52); m.panel(*F, s - 1.6, s + 1.6, 10, 10.6, lt, 0.6); m.panel(*F, s - 0.45, s + 0.45, 16, 17.6, lt, 0.7)
    for v in (-12.2, -10.8, -4.7, -2.95, 2.95, 4.7, 10.8, 12.2): m.box(46.3, 48.3, v - 0.85, v + 0.85, 6.3, 7.7, lt); m.column(47.35, v, 0.68, 7.7, 19, lt, 12)
    m.box(46, 48.3, -14.8, 15, 19, 20.4, st); m.box(46, 49.3, -15.6, 15.8, 20.4, 21.5, lt)
    G = ((45.5, -14.4), (45.5, 14.6)); m.panel(*G, 0, 29, 26.4, 27.4, lt, 0.7); m.panel(*G, 0, 29, 21.5, 22.2, lt, 0.4)
    for v in (-11.4, -3.85, 3.85, 11.4):
        for x in (-0.65, 0.65): m.rev(46.1, v + x, [(0.55, 22.2, sh), (0.6, 23.4, sh), (0.42, 24.6, sh), (0.1, 25, sh)], 7); m.rev(46.1, v + x, [(0.05, 24.9, sh), (0.32, 25.3, sh), (0.05, 25.8, sh)], 6)
    g = m._on((26.5, -15.4), (26.5, 15.1)); K = 15.4; f = g[1]                                                    # the gable of the wing behind
    m.face([f(K - 11, 35.8, 0.3), f(K + 11, 35.8, 0.3), f(K, 39.8, 0.3)], sh); m.panel((26.5, -15.4), (26.5, 15.1), 0, 30.5, 34.4, 35.4, lt, 0.5)
    # the walls: arched windows below, square ones above, half columns between, cornice and balustrade
    def wall(p, q, n, cols=True):
        L = math.dist(p, q); w = L / n
        for i in range(n):
            s = w * (i + 0.5); m.arch(p, q, s, 3, 6.4, 12.2, lt, 0.25, n=10); m.arch(p, q, s, 2.3, 6.9, 11.8, win, 0.38, n=10); m.panel(p, q, s - 1.35, s + 1.35, 13.4, 16.8, lt, 0.25); m.panel(p, q, s - 1, s + 1, 13.7, 16.4, win, 0.38)
        if cols: [m.panel(p, q, max(0, w * i - 0.5), min(L, w * i + 0.5), 6, 19, lt, 0.6) for i in range(n + 1)]
        m.panel(p, q, 0, L, 5.2, 6, lt, 0.45)
    wall((40, 15), (40.2, 58.8), 7); wall((39.9, -59), (39.9, -14.4), 7); wall((-41, -59.2), (39.8, -59.2), 12); wall((40, 59), (5.5, 59), 5); wall((-6.5, 59), (-41, 59), 5)
    D = ((5.4, 59.65), (-6.3, 59.6)); m.arch(*D, 5.85, 5.4, 0.4, 11.4, lt, 0.3, n=14); m.arch(*D, 5.85, 4.4, 0.4, 10.8, dk, 0.42, n=14); m.panel(*D, 4.6, 7.1, 0.4, 5, (112, 84, 58), 0.52); [m.panel(*D, x - 0.9, x + 0.9, 13.7, 16.4, win, 0.3) for x in (2.6, 5.85, 9.1)]     # the 42nd Street door
    for a in ([(40.1, 15.2), (40.2, 59), (-41.2, 58.9)], [(-41.2, -59.2), (39.9, -59.2), (39.9, -14.6)]):
        for p, q in zip(a, a[1:]):
            for z0, z1, o, col in ((18.9, 19.5, 0.5, lt), (20.2, 21, 1.4, lt), (22.4, 23.1, 0.4, lt)):
                L = math.dist(p, q); e = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (e[1], -e[0]); m.prism([p, q, (q[0] + n[0] * o, q[1] + n[1] * o), (p[0] + n[0] * o, p[1] + n[1] * o)], z0, z1, col)
    # Bryant Park side: the book stacks' tall slits, the reading room's arched windows over them
    B = ((-42, 47), (-42, -47)); w = 94 / 9
    for i in range(9):
        s = w * (i + 0.5); m.arch(*B, s, 6.6, 23.4, 32.6, lt, 0.3, n=14); m.arch(*B, s, 5.6, 23.8, 32, win, 0.42, n=14); [m.panel(*B, s + x - 0.1, s + x + 0.1, 23.8, 30, lt, 0.52) for x in (-1.4, 0, 1.4)]
        for x in (-3.1, -1.05, 1.05, 3.1): m.panel(*B, s + x - 0.32, s + x + 0.32, 5, 21.4, win, 0.35)
    m.panel(*B, 0, 94, 22, 22.7, lt, 0.5); m.panel(*B, 0, 94, 34.4, 35.4, lt, 0.7)
    # Patience and Fortitude, lying either side of the steps and facing the avenue
    for v in (-15.4, 15.4):
        m.box(58.6, 65.4, v - 1.7, v + 1.7, 0, 6.6, lt); m.box(59, 63.2, v - 0.9, v + 0.9, 6.6, 8.1, st); m.rod((60, v, 7.8), (63.4, v, 8.6), 1.7, 1.5, st); m.rev(63.5, v, [(0.6, 8, sh), (1.15, 8.7, sh), (1.05, 9.7, sh), (0.3, 10.4, sh)], 8); m.box(64.2, 65, v - 0.45, v + 0.45, 8.8, 9.6, lt)
        for x in (-0.7, 0.7): m.box(62.8, 65.2, v + x - 0.28, v + x + 0.28, 6.6, 7.2, st)
    m.best((1, -0.42), (32, 0), 104, 64)


@tower('Flatiron Building', -73.989651, 40.741008, -29)                                                        # the city's own shape, dressed: the prow points up v, Fifth Avenue is at -u, Broadway at +u
def flatiron(m):
    m.city((198, 182, 156))
    lt, st, win, sh, cu = (218, 206, 182), (198, 182, 156), (66, 68, 74), (164, 148, 122), (112, 120, 112)
    R = m.section(30)[0]; top = 87.2; fl = 3.95
    zs = [9.6 + fl * k for k in range(19)]                                                                     # sills, floor by floor
    for p, q in zip(R, R[1:] + R[:1]):
        L = math.dist(p, q)
        if L < 0.9: continue
        n = max(1, round(L / 1.95)) if L > 6 else 1; w = L / n
        for i in range(n):
            s = w * (i + 0.5); h = min(0.62, w * 0.34)
            for k, z in enumerate(zs):
                if k == 18: m.arch(p, q, s, 2 * h, z - 0.6, z + 2.5, win, 0.12, n=6)
                else: m.panel(p, q, s - h, s + h, z, z + 2.35, win, 0.12)
        if L > 6:
            k = max(2, round(L / 5.9)); w2 = L / k
            for i in range(k): m.panel(p, q, w2 * i + 0.9, w2 * (i + 1) - 0.9, 0.5, 4.6, win, 0.14); m.panel(p, q, w2 * i + 0.9, w2 * (i + 1) - 0.9, 5.4, 7.6, win, 0.14)
            for i in range(n + 1): s = min(L - 0.25, max(0.25, w * i)); m.panel(p, q, s - 0.24, s + 0.24, zs[16] - 0.4, 82.8, lt, 0.4)                                     # the columns under the cornice
        else: m.panel(p, q, 0.15, L - 0.15, 0.5, 4.6, win, 0.14)
        for z in range(9, 25, 1) if L > 6 else (): m.panel(p, q, 0, L, z + 0.0, z + 0.12, sh, 0.06)                                                                          # grooves of the stone base
    for z, h, o in ((4.8, 0.5, 0.3), (8, 0.8, 0.5), (zs[4] - 1.2, 0.8, 0.6), (zs[5] - 1.1, 0.4, 0.35), (zs[15] - 1.2, 0.5, 0.4), (zs[16] - 1.2, 0.8, 0.6), (82.8, 0.9, 0.6), (84, 0.9, 1), (84.9, 1.3, 1.9), (86.2, 1, 2.2)): m.cornice(R, z, h, o, lt)
    big = [((18.4, -19.2), (-2.6, 30.7)), ((-10.2, 30), (-10.4, -18.6))]
    for p, q in big:                                                                                           # three shallow bays on each long side, eight floors high
        L = math.dist(p, q); d, f = m._on(p, q)
        for c in (0.24, 0.5, 0.76):
            s = L * c; a, b = zs[6] - 0.8, zs[14] - 1; r = [f(s - 3.2, 0, -0.1), f(s + 3.2, 0, -0.1), f(s + 2.2, 0, 0.95), f(s - 2.2, 0, 0.95)]; m.prism([x[:2] for x in r], a, b, st)
            u, v = f(s - 2.2, 0, 0.95)[:2], f(s + 2.2, 0, 0.95)[:2]
            for z in zs[6:14]: [m.panel(u, v, x - 0.5, x + 0.5, z, z + 2.35, win, 0.1) for x in (0.8, 2.2, 3.6)]
            m.panel(u, v, 0, 4.4, a, a + 0.5, lt, 0.2); m.panel(u, v, 0, 4.4, b - 0.5, b, lt, 0.2)


@nyc('City Hall', -74.005992, 40.712745, -34)                                                                  # the city's own shape, dressed: the front, to the park, is at -v
def cityhall(m):
    m.city((228, 222, 208))
    lt, sh, win, brn, dk, gr = (240, 235, 224), (198, 190, 174), (84, 92, 104), (178, 142, 126), (84, 80, 78), (170, 168, 164)
    def front(p, q, n, top=16.2, up='sq'):
        """Two floors: arched windows below, tall ones above, on a brownstone foot, under a cornice and balustrade."""
        L = math.dist(p, q); w = L / n
        m.panel(p, q, 0, L, 0, 2, brn, 0.12); m.panel(p, q, 0, L, 2, 2.4, lt, 0.3); m.panel(p, q, 0, L, 8, 8.6, lt, 0.35); m.panel(p, q, 0, L, top - 1.7, top - 1.1, lt, 0.3); m.panel(p, q, 0, L, top - 0.9, top - 0.2, lt, 0.7)
        for i in range(n):
            s = w * (i + 0.5); m.arch(p, q, s, 2, 3, 6.9, lt, 0.16); m.arch(p, q, s, 1.4, 3.1, 6.5, win, 0.28)
            if up == 'arch': m.arch(p, q, s, 2.4, 8.9, 13.9, lt, 0.16); m.arch(p, q, s, 1.8, 9, 13.5, win, 0.28)
            else: m.panel(p, q, s - 1.05, s + 1.05, 9.1, 13.4, lt, 0.16); m.panel(p, q, s - 0.75, s + 0.75, 9.3, 12.9, win, 0.28)
            m.panel(p, q, s - 0.05, s + 0.05, 9.2, 13, lt, 0.36); m.panel(p, q, s - 0.6, s + 0.6, 0.4, 1.6, dk, 0.2)
        for i in range(n + 1): s = min(L - 0.3, max(0.3, w * i)); m.panel(p, q, s - 0.28, s + 0.28, 2.4, 8, lt, 0.3); m.panel(p, q, s - 0.28, s + 0.28, 8.6, top - 1.7, lt, 0.3)
    front((-33, -18.45), (-21, -18.5), 3); front((21.5, -18.2), (33.3, -18.1), 3); front((-21, -18.4), (-21, -11.5), 2); front((21.45, -11.3), (21.45, -18.2), 2)
    front((-21, -11.5), (-8.7, -11.45), 4); front((8.9, -11.4), (21.4, -11.3), 4)
    front((33.3, -18.1), (33.15, 14.4), 9); front((-33.3, 14), (-33, -18.4), 9); front((33.1, 14.4), (8.95, 14.2), 7); front((-9.4, 14.1), (-33.3, 14), 7); front((8.9, 17.6), (-9.4, 17.5), 5)
    # the middle: five arched windows, attic, and the porch of columns with its steps
    C = ((-8.6, -11.45), (8.9, -11.4)); w = 3.4
    for i in range(5):
        s = 8.75 + (i - 2) * w; m.arch(*C, s, 2.5, 9.6, 14.2, lt, 0.16); m.arch(*C, s, 1.9, 9.6, 13.8, win, 0.28); m.panel(*C, s - 0.7, s + 0.7, 17, 18.6, win, 0.25)
    for i in range(6): s = 8.75 + (i - 2.5) * w; m.panel(*C, s - 0.3, s + 0.3, 9.1, 14.6, lt, 0.35); m.panel(*C, s - 0.3, s + 0.3, 16.4, 19, lt, 0.35)
    m.panel(*C, 0, 17.5, 14.6, 15.2, lt, 0.4); m.panel(*C, 0, 17.5, 15.4, 16.2, lt, 0.8); m.panel(*C, 0, 17.5, 19, 19.7, lt, 0.7)
    D = ((-8.5, -15.3), (8.9, -15.1))
    for i in range(5): s = 8.7 + (i - 2) * w; m.panel(*D, s - 1.35, s + 1.35, 2.3, 7.3, dk, 0.2); m.panel(*D, s - 0.7, s + 0.7, 2.3, 5.6, (112, 84, 60), 0.3)
    for i in range(6): m.column(0.2 + (i - 2.5) * w, -16, 0.36, 2.3, 7.5, lt, 10)
    m.box(-8.9, 9.3, -16.6, -15, 7.5, 8.3, lt); m.box(-8.9, 9.3, -16.6, -16.3, 8.3, 9.3, lt)
    for k in range(6): m.box(-10.6 - 0.35 * k, 11 + 0.35 * k, -17.2 - 0.75 * k, -15.1, 0, 2.3 - 0.38 * k, (214, 198, 172), (206, 190, 164))
    # the cupola: arched windows, dome, and Justice with her scales
    c = (-0.35, -2.6); ring = disc(*c, 3.35, 8, 0.5); m.prism(ring, 20, 21.6, lt); r2 = disc(*c, 2.95, 8, 0.5); m.prism(r2, 21.6, 28.6, (228, 222, 208))
    for p, q in zip(r2, r2[1:] + r2[:1]): L = math.dist(p, q); m.arch(p, q, L / 2, 1.2, 22.6, 27, win, 0.12); m.panel(p, q, -0.2, 0.25, 21.6, 28, lt, 0.2)
    m.prism(disc(*c, 3.5, 8, 0.5), 28, 28.8, lt)
    m.rev(*c, [(2.7, 28.8, lt), (2.7, 30, lt), (2.6, 31, lt), (2.1, 32.4, lt), (1.2, 33.5, lt), (0.8, 33.8, lt), (0.8, 34.8, lt), (0.02, 35, lt)], 16)
    m.rev(*c, [(0.65, 34.8, lt), (0.5, 36.4, lt), (0.6, 37.8, lt), (0.2, 38.4, lt), (0.33, 38.8, lt), (0.02, 39.4, lt)], 8); m.rod((c[0], c[1], 37.6), (c[0] + 1.3, c[1], 39.8), 0.22, 0.22, lt); m.rod((c[0], c[1], 37.4), (c[0] - 1.3, c[1], 36.8), 0.22, 0.22, lt)
    for u, v in ((-26, -10.2), (-7.6, -10.2), (7.8, -10.2), (27.2, -10.2)): m.rod((u, v, 16), (u, v, 29), 0.16, 0.16, (226, 226, 224))
    for u, col in ((-26, (60, 80, 140)), (-7.6, (178, 60, 60)), (7.8, (60, 80, 140)), (27.2, (214, 130, 60))): m.box(u, u + 2.2, -10.24, -10.16, 26.4, 27.9, col)
    m.best((-0.32, -1), (0, -8), 84, 66)


@nyc('Trinity Church', -74.012217, 40.708025, -32)                                                             # the city's own shape, dressed: the tower, on Broadway, is at +u
def trinity(m):
    m.city((148, 116, 98))
    lt, sh, win, brz, gold = (172, 138, 116), (118, 92, 78), (58, 58, 66), (128, 88, 54), (222, 188, 104)
    def lancets(p, q, s, w, z0, z1, k=3):
        m.arch(p, q, s, w + 0.8, z0 - 0.3, z1 + 0.5, lt, 0.25, pointed=True); m.arch(p, q, s, w, z0, z1, win, 0.36, pointed=True)
        for j in range(1, k): x = s - w / 2 + w * j / k; m.panel(p, q, x - 0.1, x + 0.1, z0, z1 - w * 0.5, lt, 0.46)
        if k > 2: m.panel(p, q, s - w / 2, s + w / 2, z1 - w - 0.1, z1 - w + 0.12, lt, 0.46)
    pin = lambda u, v, r, z0, z1, z2: (m.box(u - r, u + r, v - r, v + r, z0, z1, lt), m.rev(u, v, [(r * 1.5, z1, lt), (0.03, z2, lt)], 4, 0.5))
    def merlons(p, q, z):
        d, f = m._on(p, q); n = max(1, int(d // 1.5)); m.panel(p, q, 0, d, z - 0.8, z - 0.3, lt, 0.4)
        for i in range(n):
            s = d * (i + 0.5) / n; a, b, c, e = f(s - 0.4, z, 0.25)[:2], f(s + 0.4, z, 0.25)[:2], f(s + 0.4, z, -0.15)[:2], f(s - 0.4, z, -0.15)[:2]; m.prism([a, b, c, e], z - 0.3, z + 0.7, lt)
    # the long sides: five bays and the porch, windows below and above, buttresses with pinnacles
    b = 5.45
    for g, va, vc, vp in ((-1, -10.15, -4.75, -14.4), (1, 13.7, 7.25, 18.4)):
        A = lambda v, u0, u1: ((u0, v), (u1, v)) if g < 0 else ((u1, v), (u0, v))
        p, q = A(va, -5.8, 21.4)
        for i in range(5): lancets(p, q, b * (i + 0.5), 2.5, 3.2, 11.4)
        merlons(*A(va, -5.8, 26.7), 14.6)
        for i in range(6): u = -5.8 + b * i; m.box(u - 0.45, u + 0.45, min(va, va + g * 1.3), max(va, va + g * 1.3), 0, 8, lt); m.box(u - 0.4, u + 0.4, min(va, va + g * 0.8), max(va, va + g * 0.8), 8, 13, lt); pin(u, va + g * 0.2, 0.42, 13, 16.4, 19.6)
        p, q = A(vc, -17.7, 26.8); n = 8; w = 44.5 / n
        for i in range(n): lancets(p, q, w * (i + 0.5), 2.5, 17.2, 22.6)
        for i in range(n + 1): pin(-17.7 + w * i, vc, 0.42, 15.6, 26.6, 30.6)
        merlons(p, q, 25.4)
        p, q = A(vp, 21.4, 26.7); L = 5.3; m.arch(p, q, L / 2, 3.6, 0, 7.4, lt, 0.25, pointed=True); m.arch(p, q, L / 2, 2.6, 0, 6.6, brz, 0.36, pointed=True); m.panel(p, q, L / 2 - 1.3, L / 2 + 1.3, 3.7, 4, lt, 0.46); m.panel(p, q, L / 2 - 0.06, L / 2 + 0.06, 0, 6.4, sh, 0.46)
        d, f = m._on(p, q); m.face([f(-0.2, 8.6, 0.3), f(L + 0.2, 8.6, 0.3), f(L / 2, 11.4, 0.3)], lt)
        for u in (21.4, 26.7): pin(u, vp, 0.5, 0, 9.4, 13.4)
    for p, q, n in (((-25.4, -23.95), (-2.6, -23.85), 4), ((-6.3, 20.2), (-24.2, 20.2), 3)):                      # the vestry and the chapel by the west end
        L = math.dist(p, q); [lancets(p, q, L / n * (i + 0.5), 2.2, 3, 9) for i in range(n)]; merlons(p, q, 11.4)
        for i in range(n + 1): s = min(L - 0.4, max(0.4, L / n * i)); m.panel(p, q, s - 0.4, s + 0.4, 0, 10.6, lt, 0.7)
    lancets((-17.75, 7.2), (-17.75, -4.8), 6, 6.4, 14, 23.4, 5)                                                # the great west window
    # the tower: door, window, clock, belfry, then the ribbed spire
    T = {'e': ((37.15, -0.9), (37.1, 4.7)), 's': ((29.6, -2.75), (35.7, -2.75)), 'n': ((35.6, 6.85), (29.6, 6.75)), 'w': ((28.55, 5), (28.55, -1))}
    p, q = T['e']; m.arch(p, q, 2.8, 5, 0, 10, lt, 0.3, pointed=True); m.arch(p, q, 2.8, 4, 0, 9, sh, 0.42, pointed=True); m.arch(p, q, 2.8, 3, 0, 7.9, win, 0.52, pointed=True); m.panel(p, q, 1.5, 4.1, 0, 4.6, brz, 0.62)
    lancets(p, q, 2.8, 3.2, 13.6, 22.6)
    for k, (p, q) in T.items():
        c = math.dist(p, q) / 2
        if k in 'sn': lancets(p, q, c, 2, 14, 21.6, 2)
        if k != 'w' : m.panel(p, q, c - 1.8, c + 1.8, 25.6, 29.2, lt, 0.3); m.disc_on(p, q, c, 27.4, 1.6, (52, 52, 58), 0.42, 18); m.disc_on(p, q, c, 27.4, 1.3, (214, 206, 188), 0.5, 18); d, f = m._on(p, q); m.face([f(c - 0.09, 27.4, 0.6), f(c + 0.09, 27.4, 0.6), f(c + 0.09, 28.5, 0.6), f(c - 0.09, 28.5, 0.6)], win); m.face([f(c, 27.3, 0.6), f(c + 0.8, 27.3, 0.6), f(c + 0.8, 27.5, 0.6), f(c, 27.5, 0.6)], win)
        lancets(p, q, c, 2.6, 31.4, 42, 2)
        for z in (30.2, 43.6) if k == 'w' else (12.4, 24, 30.2, 43.6): m.panel(p, q, 0, 2 * c, z, z + 0.5, lt, 0.4)
        merlons(p, q, 45)
    for k in range(8):
        t = math.radians(22.5 + 45 * k); P = lambda r: (32.85 + r * math.cos(t), 2 + r * math.sin(t)); m.rod((*P(3.95), 47), (*P(0.12), 86.6), (0.42, 0.42), (0.26, 0.26), lt)
        for z in range(50, 82, 4): r = 3.95 * (86.6 - z) / 39.6; e = P(r + 0.1); m.box(e[0] - 0.24, e[0] + 0.24, e[1] - 0.24, e[1] + 0.24, z, z + 0.7, lt)
    m.rod((32.85, 2, 86), (32.85, 2, 90), 0.25, 0.25, gold); m.rod((32.85, 1, 88.6), (32.85, 3, 88.6), 0.25, 0.25, gold)
    m.best((0.8, -1), (6, 0), 104, 62)


@nyc('Whitney Museum', -74.008953, 40.739608, -4)                                                              # drawn afresh: the city's shape drops every overhang to the ground. West Street is at -u, Gansevoort Street at -v
def whitney(m):
    m.keep()
    st, st2, con, gl, fr, dk, deck = (206, 214, 220), (184, 194, 202), (176, 178, 178), (74, 90, 108), (150, 164, 176), (60, 64, 70), (170, 166, 158)
    m.prism([(-31, -10), (27, -10), (27, 4.5), (15.7, 9.6), (-31, 9.6)], 0, 6.2, gl); G = [(-31, 9.6), (-31, -10), (27, -10), (27, 4.5)]
    for p, q in zip(G, G[1:]): L = math.dist(p, q); n = round(L / 2.4); [m.panel(p, q, L * i / n - 0.07, L * i / n + 0.07, 0, 6.2, fr, 0.12) for i in range(n + 1)]
    for u, v in ((-38.5, -14), (-38.5, -3), (-24, -14.5), (-8, -14.5), (8, -14.5), (24, -14.5), (36, -13), (36, 2)): m.rod((u, v, 0), (u, v, 6.6 if u < 30 else 15.2), 0.5, 0.5, st2)
    slab = lambda r, z0, z1, c, top=deck: (m.prism(r, z0, z1, c, top), m.cap(ccw(r), z0, st2))
    slab([(-41.3, -16.8), (30, -16.55), (30, 4.8), (-41.3, -0.8)], 6.2, 14.9, st); m.prism([(-40.9, -16.4), (30, -16.2), (30, 4.6), (-38, 3)], 14.9, 15.4, dk); slab([(-41.4, -16.9), (41.2, -16.5), (41.2, 4.8), (-41.5, 5)], 15.4, 25, st)
    # the leaning galleries above, stepping down in terraces to the east
    a = ccw([(-39, -16.6), (10.6, -15.4), (10.6, 4), (-32.6, 4), (-36.6, -1)]); b = ccw([(-34.9, -12.6), (10.6, -9.3), (10.6, 4), (-29, 4), (-32.4, 0)])
    m.loft(a, 25, b, 46.4, st); m.cap(b, 46.4, deck)
    for i in range(6): u = -27 + 6 * i; m.face([(u, -9, 46.5), (u + 5, -8.6, 46.5), (u + 5, 3.4, 48.4), (u, 3.4, 48.4)], (120, 134, 148)); m.face([(u + 5, 3.4, 46.5), (u, 3.4, 46.5), (u, 3.4, 48.4), (u + 5, 3.4, 48.4)], st)
    slab([(10.6, -10.6), (21.1, -8.6), (21.1, 4.1), (10.6, 4.1)], 25, 39.2, st); slab([(21.1, -10.4), (31.5, -8.5), (31.4, 4.2), (21.1, 4.2)], 25, 32.2, st)
    for (p, q), z0, z1 in (((((21.1, -8.6), (21.1, 4.1))), 33, 36.8), ((((31.5, -8.5), (31.4, 4.2))), 26, 29.8), ((((10.6, -9), (10.6, 4))), 40, 43.6)): L = math.dist(p, q); m.panel(p, q, 1, L - 1, z0, z1, gl, 0.15); [m.panel(p, q, x - 0.08, x + 0.08, z0, z1, fr, 0.25) for x in np.linspace(1, L - 1, 6)]
    def rail(r, z):
        for p, q in zip(r, r[1:]): m.rod((*p, z + 1.1), (*q, z + 1.1), 0.12, 0.12, dk); n = max(1, round(math.dist(p, q) / 3)); [m.rod((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z), (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 1.1), 0.1, 0.1, dk) for i in range(n + 1)]
    rail([(-41.2, 4.6), (-41.2, -16.7), (41, -16.3), (41, 4.6)], 25); rail([(21.2, -10.2), (31.3, -8.4), (31.2, 4)], 32.2); rail([(10.8, -10.4), (20.9, -8.5), (20.9, 4)], 39.2); rail([(-32.2, 0), (-34.7, -12.4), (10.4, -9.2)], 46.4)
    for (u0, z0), (u1, z1) in (((33, 25), (24, 32.2)), ((22.5, 32.2), (13.5, 39.2)), ((12, 39.2), (3, 46.4))): m.rod((u0, -11.4, z0 + 0.2), (u1, -11.4, z1 + 0.2), 1.5, 0.3, dk); m.rod((u0, -12.1, z0 + 1.2), (u1, -12.1, z1 + 1.2), 0.1, 0.1, dk); m.box(min(u1, u1 - 1.6), u1, -12.2, -9.2, z1 - 0.1, z1 + 0.2, dk)                    # the outdoor stairs
    # the concrete half behind, with its glazed stair
    N = [(-32.4, 4), (15.85, 4.1), (15.7, 24.25), (6, 24.2), (6, 21.85), (-17, 21.8), (-23.9, 11.2), (-29.3, 14.8), (-32.5, 11.3)]; m.prism(N, 0, 50.2, con, deck)
    m.prism([(-33.4, 8), (-29.3, 14.8), (-24.6, 21.8), (-17, 21.8), (-23.9, 11.2)], 6.2, 25, con, deck); m.box(-20, 4, 4.2, 10, 50.2, 54, st2, deck); slab([(15.8, 4.1), (34.4, 4.2), (34.3, 9.9), (15.8, 9.6)], 6.2, 39.2, con); slab([(34.4, 4.8), (43.8, 4.8), (43.8, 10.2), (34.3, 9.9)], 15.4, 32.2, con)
    m.panel((-32.5, 11.3), (-32.4, 4), 2.6, 5, 26, 49, gl, 0.15); [m.panel((-32.5, 11.3), (-32.4, 4), 2.6, 5, z, z + 0.4, fr, 0.25) for z in range(29, 48, 3)]
    B = ((6, 21.85), (-17, 21.8)); [m.panel(*B, 3 + 6 * i, 6.6 + 6 * i, z, z + 2, gl, 0.15) for i in range(3) for z in (10, 18, 27, 35, 43)]
    # the big west windows, the seams of the steel plates, the small south windows
    W = ((-41.5, 5), (-41.4, -16.9)); m.panel(*W, 0.3, 21.6, 16.6, 24, fr, 0.12); [m.panel(*W, 0.6 + 2.34 * i, 0.6 + 2.34 * i + 2.1, 17.8, 23.4, gl, 0.22) for i in range(9)]
    W = ((-41.3, -0.8), (-41.3, -16.8)); m.panel(*W, 3, 15.2, 7.8, 13.8, fr, 0.12); [m.panel(*W, 3.2 + 1.2 * i, 3.2 + 1.2 * i + 1.05, 8.1, 13.5, gl, 0.22) for i in range(10)]
    F = ((-41.4, -16.9), (41.2, -16.5)); [m.panel(*F, s - 0.05, s + 0.05, 15.4, 25, st2, 0.05) for s in np.arange(2.4, 82, 2.4)]; F2 = ((-41.3, -16.8), (30, -16.55)); [m.panel(*F2, s - 0.05, s + 0.05, 6.2, 14.9, st2, 0.05) for s in np.arange(2.4, 71, 2.4)]
    m.box(-34, 24, -17.9, -16.7, 23.9, 24.3, dk); [m.panel(*F, s, s + 2.4, z, z + 1, gl, 0.15) for s, z in ((58, 17.4), (62, 17.4))]; m.panel(*F, 60.5, 61.9, 19.6, 22.8, gl, 0.15); [m.panel(*F2, s, s + 2.4, 11.6, 12.6, gl, 0.15) for s in (56, 60, 64)]
    for f in range(1, 21): t = f / 21; p, q = (-39 + 49.6 * t, -16.6 + 1.2 * t), (-34.9 + 45.5 * t, -12.6 + 3.3 * t); m.face([(p[0] - 0.06, p[1] - 0.12, 25), (p[0] + 0.06, p[1] - 0.12, 25), (q[0] + 0.06, q[1] - 0.12, 46.4), (q[0] - 0.06, q[1] - 0.12, 46.4)], st2)
    E = ((41.2, -16.5), (41.2, 4.8)); m.panel(*E, 1.5, 19.8, 17.2, 23.6, gl, 0.15); [m.panel(*E, s - 0.08, s + 0.08, 17.2, 23.6, fr, 0.25) for s in np.linspace(1.5, 19.8, 8)]
    m.best((-1, -0.85), (-6, 0), 104, 66)


@nyc('Madison Square Garden', -73.993399, 40.750483, -29)                                                      # the city's own shape, dressed: Eighth Avenue is at -u, 33rd Street at +v
def garden(m):
    m.city((186, 178, 168)); ring = m.section(30)[0]; low = [(z, Polygon(m.section(z)[0])) for z in (10, *range(22, 40, 2))]
    brn, br2, org, gl, fr, gry, lit = (142, 112, 86), (112, 86, 66), (226, 98, 58), (54, 62, 78), (112, 122, 136), (190, 190, 188), (226, 178, 96)
    cu, n, K = -7.5, 40, 5; R = lambda r, t: (cu + r * math.cos(t), r * math.sin(t)); st = 2 * math.pi / n
    for i in range(n):                                                                                         # the drum: ribbed brown panels between lit orange fins, under an orange rim
        t = st * i; ts = [t + st * j / K for j in range(K + 1)]
        for a, b in zip(ts, ts[1:]):
            m.panel(R(65, a), R(65, b), 0, math.dist(R(65, a), R(65, b)), 4.4, 41.2, brn, 0); s = math.dist(R(65, a), R(65, b)); [m.panel(R(65, a), R(65, b), s * x, s * x + 0.35, 4.4, 41.2, br2, 0.12) for x in (0.2, 0.62)]
            m.panel(R(65, a), R(65, b), 0, s, 41.2, 43.6, org, 0.7); m.face([(*R(65.7, a), 43.6), (*R(65.7, b), 43.6), (*R(63.6, b), 43.6), (*R(63.6, a), 43.6)], org); m.face([(*R(63.6, a), 43.6), (*R(63.6, b), 43.6), (*R(63.6, b), 42.4), (*R(63.6, a), 42.4)], org)
        p, q, r, s = R(64.8, t - 0.007), R(64.8, t + 0.007), R(66, t + 0.007), R(66, t - 0.007); m.prism([p, q, r, s], 4.4, 41.2, org)
        m.panel(R(65, t), R(65, t + st), 0.3, 9.9, 0.4, 4, (92, 88, 84), 0)
    # what stands out of the drum: glass towers and front to Eighth Avenue, plain stair towers at the back
    def glass(p, q, z0, z1, w=1.9, h=3.6):
        L = math.dist(p, q); m.panel(p, q, 0, L, z0, z1, gl, 0.15)
        for i in range(max(1, round(L / w)) + 1): s = L * i / max(1, round(L / w)); m.panel(p, q, max(0, s - 0.07), min(L, s + 0.07), z0, z1, fr, 0.27)
        z = z0 + h
        while z < z1 - 1: m.panel(p, q, 0, L, z - 0.07, z + 0.07, fr, 0.27); z += h
    for p, q in zip(ring, ring[1:] + ring[:1]):
        c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); r = math.hypot(c[0] - cu, c[1]); L = math.dist(p, q)
        if r < 65.6 or L < 0.6: continue
        if c[0] < -40: glass(p, q, 4.4 if abs(c[1]) > 35.5 else 21, 38.8 if abs(c[1]) > 35.5 else 40.6)
        else: m.panel(p, q, 0, L, 0, 39, gry, 0.12); [m.panel(p, q, 0, L, z, z + 0.3, (160, 158, 154), 0.2) for z in (8, 16, 24, 32)]
    for z0, z1, k in ((4.4, 20.4, 0), (20.4, 0, 1)):                                                            # the lower glass front between them, as high as the city has it
        o = list(low[k][1].exterior.coords)
        for p, q in zip(o, o[1:]):
            c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); L = math.dist(p, q)
            if c[0] > -55 or abs(c[1]) > 47 or L < 0.6 or (c[0] < -78 and k == 0) or math.hypot(c[0] - cu, c[1]) < 65.4: continue
            i = Point(c[0] + 0.4, c[1] * 0.99); t = z1 or max(z for z, g in low if g.contains(i)) + 0.6
            if t < 37: glass(p, q, z0, t)
    for p, q in (((-50.7, 57.3), (-61.5, 46.8)), ((-60.4, -49.1), (-51.5, -57.4))):                              # the big screens on the corner towers
        L = math.dist(p, q); m.panel(p, q, 0.8, L - 0.8, 10, 27, (40, 44, 52), 0.8); m.panel(p, q, 1.1, L - 1.1, 17.6, 26.7, (232, 150, 120), 0.9); m.panel(p, q, 1.1, L - 1.1, 10.3, 17.4, (58, 172, 214), 0.9); [m.panel(p, q, 2.2, L - x, z, z + 0.9, (240, 244, 246), 1.0) for x, z in ((3, 15), (5, 13.2), (4, 11.4))]
        for k, (a, z) in enumerate(((2, 31), (6, 34.6), (9, 31.4))): m.panel(p, q, a, min(L - 0.5, a + 3.4), z, z + 0.8, lit, 0.34)
    m.panel((-79.3, 35.2), (-79.3, -35), 0, 70.2, 0.3, 5.4, gl, 0.15); m.panel((-79.3, 35.2), (-79.3, -35), 0, 70.2, 5.4, 6.2, (50, 110, 170), 1.2); m.panel((-79.3, 35.2), (-79.3, -35), 0, 70.2, 6.6, 20.3, gry, 0.15); m.panel((-79.3, 35.2), (-79.3, -35), 0, 70.2, 17.4, 19.6, gl, 0.3)
    for i in range(15): m.panel((-79.3, 35.2), (-79.3, -35), 5 * i - 0.06 + 0.1, 5 * i + 0.16, 6.6, 20.3, (150, 150, 150), 0.32)
    for s in (12, 58.2): m.panel((-79.3, 35.2), (-79.3, -35), s - 6, s + 6, 8.6, 15.6, (58, 172, 214), 0.6); m.panel((-79.3, 35.2), (-79.3, -35), s - 5.6, s - 0.4, 9, 15.2, (232, 150, 120), 0.7)
    m.box(-83.6, -79.4, -12, 12, 4.6, 7.4, (40, 92, 150)); [m.box(-83.75, -83.6, v - 1.2, v + 1.2, 5.4, 6.6, (240, 244, 246)) for v in (-8, 0, 8)]
    E = ((95.95, -24.1), (95.95, 24.1)); m.panel(*E, 0, 48.2, 0.4, 5, gl, 0.15); [m.panel(*E, 1 + 4.7 * i, 4.7 + 4.7 * i, 7, 13.4, gl, 0.15) for i in range(10)]
    m.best((-1, 0.75), (-14, 6), 176, 62)


@tower('Metropolitan Life Tower', -73.987357, 40.741268, -29)                                                  # drawn afresh: the city's shape has a thin green stick for the pyramid, and stops 10 m short. Madison Avenue is at -u, 24th Street at +v
def metlifetower(m):
    m.keep()
    st, lt, sh, win, dk, gold = (216, 210, 198), (232, 227, 216), (182, 176, 164), (72, 80, 92), (62, 64, 70), (222, 176, 82)
    cu, cv = -0.4, -0.5; B = lambda a, b: rect(cu - a, cu + a, cv - b, cv + b); sides = lambda r: [(p, q, math.dist(p, q)) for p, q in zip(r, r[1:] + r[:1])]
    R = B(12.9, 11.8); m.prism(R, 0, 137.4, st, sh)
    fl = 3.95; zs = [19.5 + fl * k for k in range(24)]; clock = 104.2
    for p, q, L in sides(R):
        c = L / 2; g = L * 0.285
        for x in (0.0, L): m.panel(p, q, max(0, x - 1.1), min(L, x + 1.1), 17, 120, lt, 0.2)                    # corner strips, and flat piers between the three groups of windows
        for x in (c - g / 2, c + g / 2): m.panel(p, q, x - 0.45, x + 0.45, 17, 96, lt, 0.2)
        for z in zs:
            for k in (-1, 0, 1):
                if k == 0 and abs(z + 1.2 - clock) < 7: continue
                for j in (-1, 0, 1): s = c + g * k + 1.65 * j; m.panel(p, q, s - 0.56, s + 0.56, z, z + 2.35, win, 0.12)
                m.panel(p, q, c + g * k - 2.4, c + g * k + 2.4, z - 0.5, z - 0.15, lt, 0.16)
        for i in range(5): s = L * (i + 0.5) / 5; m.panel(p, q, s - 1.9, s + 1.9, 0.4, 5.2, win, 0.14); m.panel(p, q, s - 1.5, s + 1.5, 7.4, 10, win, 0.14); m.panel(p, q, s - 1.5, s + 1.5, 11.6, 14.6, win, 0.14)
        # the clock, 8 m across, in its square frame
        m.panel(p, q, c - 5, c + 5, clock - 5, clock + 5, lt, 0.25); m.disc_on(p, q, c, clock, 4.6, sh, 0.35, 32); m.disc_on(p, q, c, clock, 4.05, (238, 234, 222), 0.45, 32); m.disc_on(p, q, c, clock, 2.75, (206, 200, 186), 0.52, 28)
        d, f = m._on(p, q)
        def hand(a, r0, r1, w, col, o): x, y = math.sin(a), math.cos(a); m.face([f(c + x * r0 + y * w, clock + y * r0 - x * w, o), f(c + x * r1 + y * w, clock + y * r1 - x * w, o), f(c + x * r1 - y * w, clock + y * r1 + x * w, o), f(c + x * r0 - y * w, clock + y * r0 + x * w, o)][::-1], col)
        for k in range(12): hand(math.pi * k / 6, 2.9, 3.9, 0.2, dk, 0.56)
        hand(math.radians(305), -0.5, 2.3, 0.2, dk, 0.64); hand(math.radians(60), -0.6, 3.6, 0.14, dk, 0.7)
        for i in range(13): s = L * (i + 1) / 14; m.panel(p, q, s - 0.45, s + 0.45, 115.6, 117.4, win, 0.14)     # the row of little windows under the balcony
        # the arcade, five deep arches, and the small windows over it
        w = (L - 3.4) / 5
        for i in range(5): s = 1.7 + w * (i + 0.5); m.arch(p, q, s, w - 0.9, 122, 133.2, lt, 0.2, n=12); m.arch(p, q, s, w - 1.5, 122, 132.8, dk, 0.32, n=12); m.panel(p, q, s - 0.5, s + 0.5, 123, 125.2, (110, 116, 124), 0.42); m.panel(p, q, s - 0.5, s + 0.5, 134, 135.4, win, 0.2)
        for i in range(6): s = 1.7 + w * i; m.panel(p, q, s - 0.3, s + 0.3, 121.6, 130.6, lt, 0.55)
    for z, h, o, c in ((5.9, 0.6, 0.4, lt), (15.6, 1.1, 0.7, lt), (118.6, 0.8, 0.5, lt), (119.8, 1.2, 1.1, lt), (133.4, 0.4, 0.3, lt), (136.2, 0.6, 0.7, lt), (136.8, 0.9, 1.2, lt)): m.cornice(R, z, h, o, c)
    # the set-back storey and the stone pyramid with its rows of small dormers
    Q = B(11.1, 10); m.prism(Q, 137.4, 151, st, sh)
    for p, q, L in sides(Q):
        for z in (140.4, 145.4):
            for x in (-6.4, -1, 1, 6.4): m.panel(p, q, L / 2 + x - 0.6, L / 2 + x + 0.6, z, z + 2.3, win, 0.15)
    m.cornice(Q, 149.8, 1.2, 0.6, lt); z0, z1 = 151, 178.4; b0, b1 = (10.7, 9.6), (5.5, 4.8); m.loft(B(*b0), z0, B(*b1), z1, st)
    for a, b in zip(B(*b0), B(*b1)): m.rod((*a, z0), (*b, z1), 0.7, 0.7, lt)
    for z, n in ((154.5, 4), (160.5, 3), (166.5, 2), (172, 1)):
        t = (z - z0) / (z1 - z0); r = B(b0[0] + (b1[0] - b0[0]) * t, b0[1] + (b1[1] - b0[1]) * t)
        for p, q, L in sides(r):
            d, f = m._on(p, q)
            for i in range(n):
                s = L / 2 + (i - (n - 1) / 2) * 3.7; a, b = f(s - 0.75, z, 0.25)[:2], f(s + 0.75, z, 0.25)[:2]; e, g = f(s + 0.75, z, -0.8)[:2], f(s - 0.75, z, -0.8)[:2]
                m.prism([a, b, e, g], z - 0.2, z + 2.1, lt); m.panel(a, b, 0.35, 1.15, z + 0.3, z + 1.7, dk, 0.1)
    # the balcony, the eight-sided cupola of columns, the gilded lantern
    m.prism(B(5.9, 5.2), 178.4, 179.6, lt); m.prism(B(6.5, 5.7), 179.6, 182, st, sh); K = B(6.5, 5.7)
    for p, q, L in sides(K): [m.panel(p, q, L * (i + 0.5) / 9 - 0.3, L * (i + 0.5) / 9 + 0.3, 180.2, 181.5, dk, 0.12) for i in range(9)]
    o = lambda r: disc(cu, cv, r, 8, 0.5); m.prism(o(4.4), 182, 184.4, lt); m.prism(o(2.9), 184.4, 193.4, dk)
    for u, v in o(3.8): m.rev(u, v, [(0.5, 184.4, lt), (0.44, 192.6, lt)], 8)
    for p, q, L in sides(o(3.95)): d, f = m._on(p, q); m.arch(p, q, L / 2, L - 0.8, 184.4, 192.6, st, -0.9, n=6)
    m.prism(o(4.5), 192.6, 194.2, lt)
    m.rev(cu, cv, [(3.9, 194.2, st), (3.6, 196.4, st), (2.7, 198.8, st), (1.7, 200.4, gold), (1.7, 201, gold), (1.3, 201, gold), (1.3, 204.2, gold), (1.8, 204.2, gold), (1.5, 205.6, gold), (0.6, 207.4, gold), (0.7, 208.2, gold), (0.25, 209.2, gold), (0.03, 213.7, gold)], 12)
    m.best((-1, -0.62), (0, 0), 0, 0)


@nyc('Natural History Museum', -73.974122, 40.781308, -29)                                                   # u runs to Central Park West (the arch at u = 112), v north; 77th Street is at v = -93
def amnh(m):
    pk, sh, lime, l2, red, cu, win, gravel = (206, 160, 142), (184, 138, 122), (234, 224, 206), (214, 202, 182), (166, 84, 70), (128, 186, 172), (92, 92, 100), (190, 184, 172)
    G = 1.5; Z = lambda z: z - G
    def wing(u0, u1, v0, v1, e, r, al, col=pk, roof=red, rows=(2, 7.4, 12.8, 18.2, 23), i=0):
        q = m.box(u0, u1, v0, v1, 0, Z(e), col, False); m.cornice(q, Z(e) - 0.9, 0.9, 0.7, sh if col is pk else (206, 178, 156))
        m.allround(q, rows[:3], 2.3, 3.6, 4.6, win, margin=2.5); m.allround(q, rows[3:4], 2.3, 3.6, 4.6, win, margin=2.5, arched=True); m.allround(q, rows[4:], 1.5, 1.8, 4.6, win, margin=2.5)
        m.hip(u0 - 0.7, u1 + 0.7, v0 - 0.7, v1 + 0.7, Z(e), Z(r), roof) if al == 'h' else m.gable(u0, u1, v0, v1, Z(e), Z(r), roof, col, al, 0.6)
    # 77th Street, the oldest front: a long range with steep red roofs, square towers and round turrets at both ends, a taller middle over the carriage arches
    wing(-76, 78, -92, -73, 28.8, 33.2, 'u'); wing(-95, -73, -74, -20, 28.6, 33.2, 'v'); wing(77, 99, -74, -14, 29, 34.6, 'v'); wing(77, 99, 27, 85, 29, 34.4, 'v', (222, 194, 172), red, (2,))   # (the north wing is almost blank)
    m.box(-17, 20, -94, -72, 0, Z(32), pk, False); m.gable(-17, 20, -94, -72, Z(32), Z(40.6), red, pk, 'u', 0.6); S = ((-17, -94), (20, -94)); m.windows(*S, (8.5, 15, 21), 2.3, 4, 4.4, win, 2.5); m.windows(*S, (26.4,), 1.6, 2.6, 3.2, win, 2.5)
    for s in (6, 18.5, 31): m.face([(s - 17 - 2.6, -94.3, Z(31.5)), (s - 17 + 2.6, -94.3, Z(31.5)), (s - 17, -94.3, Z(38.5))], pk); m.panel(*S, s - 0.8, s + 0.8, Z(32), Z(34.6), win, 0.5)
    m.box(-16, 19, -101, -94, 0, 10.6, sh, (176, 150, 138)); F = ((-16, -101), (19, -101)); [m.arch(*F, s, 4.2, 0.5, 8.2, (70, 64, 66)) for s in (3.5, 10.5, 17.5, 24.5, 31.5)]
    for u in (-20.5, 23.5): m.rev(u, -96, [(3.9, 0, pk), (3.9, Z(32), sh), (4.4, Z(32), sh), (4.4, Z(33), red), (0.15, Z(41), red), (0, Z(43), red)], 12); T = disc(u, -96, 3.9, 12); [m.arch(p, q, 1, 1, z, z + 3.2, win, 0.15, n=4) for p, q in zip(T, T[1:] + T[:1]) for z in (9, 15.5, 22, 27)]
    for u, tu, du in ((-83, -99.4, -1), (89, 104.5, 1)):
        q = m.box(u - 10.5, u + 10.5, -93, -71.5, 0, Z(34.8), pk, False); m.allround(q, (2, 7.4, 12.8, 18.2, 24.5, 29), 2, 3.2, 4.4, win, margin=2.5); m.cornice(q, Z(33.8), 1, 0.8, sh); m.hip(u - 11, u + 11, -93.5, -71, Z(34.8), Z(42.6), red, 8)
        for p, r in ((q[0], q[1]), (q[1], q[2]), (q[3], q[0])):
            d, f = m._on(p, r); m.face([f(6, Z(34.8), 0.2), f(d - 6, Z(34.8), 0.2), f(d / 2, Z(41.5), 0.2)], pk); m.arch(p, r, d / 2, 1.8, Z(35.2), Z(38.6), win, 0.5)
        m.rev(tu, -97.4, [(6.6, 0, sh), (6.6, 5.5, pk), (6.2, 5.5, pk), (6.2, Z(35), sh), (7, Z(35), sh), (7, Z(36.6), sh), (6.4, Z(36.6), red), (3.4, Z(42.6), red), (1.1, Z(47.4), red), (0.3, Z(48.6), cu), (0, Z(51), cu)], 16)
        T = disc(tu, -97.4, 6.2, 16); [m.arch(p, r, 1.2, 1.3, z, z + 3.4, win, 0.15, n=4) for p, r in zip(T, T[1:] + T[:1]) for z in (1.4, 7.4, 13, 18.6, 24, 29)]
    m.box(-10, 13, -73, -14, 0, Z(29), pk, False); m.gable(-10, 13, -73, -14, Z(29), Z(32), cu, pk, 'v', 0.4); m.box(-13, 19, -20, -9.5, 0, Z(33), pk, cu)
    # behind: the lecture hall, the library stack and the halls between the courts
    for a, z, c in (((13, 24, -73, 25), 24, cu), ((23, 69, -28, -6), 38, gravel), ((26, 40, -16, -6), 44, gravel), ((23, 78, -1, 18), 32.5, gravel), ((60, 70, -2, 8), 36, gravel), ((18, 26, 2, 17), 42, gravel), ((37, 78, 18, 39), 30, gravel),
                    ((24, 78, -58, -28), 12.5, (120, 122, 120)), ((27, 78, -73, -57), 35, (176, 190, 184)), ((-66, -32, -39, -21), 28, gravel), ((-66, -14, -56, -38), 22.5, cu), ((-70, -14, -73, -56), 12.5, gravel), ((-65, -39, 35, 73), 26, cu), ((-60, 37, 14, 38), 12, gravel)):
        m.box(*a, 0, Z(z), l2 if z in (30, 32.5, 36) else sh, c)
    m.box(-39, 34, 38, 82, 0, Z(6), l2, (150, 176, 122))                                                        # the Ross Terrace
    w = (232, 230, 222); g = unary_union([Polygon(squircle(16, 18, 3, 40, -30, 4)), Polygon(squircle(19, 14, 3, 40, -52, 8)), Polygon(squircle(12, 13, 3, 40, -10, 2))]); m.slab(g, 0, 28, (222, 196, 180), w, 1.2)     # the Gilder Center of 2023: newer than the survey, its outline from the satellite
    for k in range(4): m.disc_on((-71, 16), (-71, 0), 8, 6 + 6.4 * k, 2.6 - 0.3 * k, (120, 142, 152), 0.35)
    # the Rose Center: a glass cube round a white sphere
    gl, fr = (150, 184, 200), (206, 220, 226); q = m.box(34, 71, 39, 78, Z(4), Z(33.6), gl, (222, 224, 220)); m.foot.append(q)
    for p, r in ((q[2], q[3]), (q[3], q[0]), (q[1], q[2])):
        d = math.dist(p, r); m.disc_on(p, r, d / 2, Z(18.6), 12.6, (238, 240, 240), 0.2, 32)
        for k in range(9): m.panel(p, r, d * k / 8 - 0.16, d * k / 8 + 0.16, Z(4), Z(33.6), fr, 0.4)
        for k in range(8): m.panel(p, r, 0, d, Z(4 + 4.2 * k) - 0.14, Z(4 + 4.2 * k) + 0.14, fr, 0.4)
    # Central Park West: the Roosevelt Memorial, a triumphal arch between pairs of columns, and the great barrel-vaulted hall behind it
    c = 6.5; m.box(76, 100, -15, 28, 0, Z(35), lime, False); m.gable(76, 100, -15, 28, Z(35), Z(39.2), cu, lime, 'v', 0.3)
    hole = arched(c, 11.5, 3, 21.5); body = sbox(c - 18, 0, c + 18, Z(34.6)).difference(hole); m.cut(body, 101, 108.5, lime, l2, 'u'); m.box(100, 101.1, c - 18, c + 18, 0, Z(34.6), lime, l2); m.box(100, 108.5, c - 6, c + 6, 0, 3, l2)
    B = ((101.1, c - 5.75), (101.1, c + 5.75)); m.arch(*B, 5.75, 10.5, 3, 20.8, (74, 92, 108)); [m.panel(*B, s - 0.2, s + 0.2, 3, 19, l2, 0.5) for s in (3.2, 5.75, 8.3)]; m.panel(*B, 0.4, 11, 9.6, 10.3, l2, 0.55)
    A = ((108.5, c - 18), (108.5, c + 18))
    for u, z0, z1, o in ((0, 23.2, 24.4, 1), (0, 28.6, 29.4, 0.6), (0, Z(33.6), Z(34.6), 0.5)): m.cornice(rect(100, 108.5, c - 18, c + 18), z0, z1 - z0, o, l2)
    m.panel(*A, 9.5, 26.5, 25, 28.2, l2, 0.25)
    for v in (c - 14.6, c - 8.6, c + 8.6, c + 14.6):
        m.box(108.5, 112, v - 1.7, v + 1.7, 0, 4, lime); m.column(110.4, v, 1.25, 4, 20.4, lime, 12); m.box(108.5, 112, v - 1.7, v + 1.7, 20.4, 23.6, lime); m.rev(110.6, v, [(0.9, 23.6, l2), (1, 26, l2), (0.6, 27.6, l2), (0.5, 28.4, l2), (0, 28.8, l2)], 8)
    for v in (c - 11.6, c + 11.6): m.panel(*A, v - c + 18 - 0.9, v - c + 18 + 0.9, 5, 9, l2, 0.3)
    for v0, v1 in ((-23, c - 18), (c + 18, 36)): m.box(99, 107, v0, v1, 0, 11.6, lime, l2)
    for k in range(6): m.box(108, 122 - 1.6 * k, c - 13, c + 13, 0, 0.5 * (k + 1), (222, 214, 200))
    m.best((1, -0.3), (20, -6), 215, 60)


@nyc('The Met', -73.9632, 40.7794, -29)                                                                      # u runs to Fifth Avenue (the front at u = 57), v north
def met(m):
    st, sh, rf, gy, gl, win, tile = (232, 224, 208), (208, 198, 180), (190, 166, 138), (206, 208, 206), (166, 188, 198), (74, 82, 92), (190, 112, 88)
    c = -7; f = 57
    for a, z, t in (((-107, -77, 82, 138), 20.2, gy), ((-78, -46, 80, 134), 24.1, (226, 218, 206)), ((-46, 21, 82, 138), 22, (186, 200, 208)), ((-107, -77, -160, -98), 20.6, gy), ((-78, -45, -150, -98), 24.1, (226, 218, 206)), ((-45, 21, -150, -98), 21.8, (186, 200, 214)),
                    ((-72, 20, -98, -70), 28.2, gy), ((-72, 20, -97, -91), 30.6, gy), ((-78, -12, -70, 42), 23.5, (222, 220, 214)), ((-78, -24, 42, 82), 24.8, gy), ((-34, -24, 42, 96), 27, gy), ((-12, 22, -70, -41), 22, gy), ((-12, 21, 26, 62), 18.5, rf), ((-12, 21, 62, 82), 16, gl), ((-12, 23, -41, 26), 30.3, rf), ((16, 22, -39, -33), 34.2, rf), ((16, 22, 19, 25), 33, rf),
                    ((-92, -78, -62, 32), 18, gl)): m.box(*a, 0, z, st if a[1] > 22 else sh, t)
    m.rev(-104, -14, [(15, 0, sh), (15, 11, gl), (0.2, 19, gl)], 4, 0.5)                                        # the Lehman wing's glass pyramid
    for v0, v1, a, b in ((138, 147, 21.8, 7), (-150, -161, 21.8, 4)):                                             # the two sloping walls of glass: the Temple of Dendur's and the Rockefeller wing's
        m.face([(-46, v0, a), (21, v0, a), (21, v1, b), (-46, v1, b)], gl); m.face([(-46, v1, b), (21, v1, b), (21, v1, 0), (-46, v1, 0)], sh); [m.face([(u, v0, 0), (u, v1, 0), (u, v1, b), (u, v0, a)], sh) for u in (-46, 21)]
        for k in range(13): u = -46 + 67 * k / 12; m.face([(u - 0.2, v0, a + 0.35), (u + 0.2, v0, a + 0.35), (u + 0.2, v1, b + 0.35), (u - 0.2, v1, b + 0.35)], st)
    # the wings on Fifth Avenue, flat and long, and the pavilions that end them
    for v0, v1 in ((26, 84), (-100, -41)):
        z = 19.6 if v0 > 0 else 21.4; q = m.box(20, 53.5, v0, v1, 0, z, st, rf); m.box(24, 46, v0 + 4, v1 - 4, z, z + 1.7, st, rf); F = ((53.5, v0), (53.5, v1)); L = v1 - v0
        m.cornice(q, 16.4, 1.2, 1, sh); m.panel(*F, 0, L, 3.2, 4, sh, 0.45); n = 9; g = (L - 2) / n
        for k in range(n):
            s = 1 + g * (k + 0.5); m.panel(*F, s - 1.35, s + 1.35, 6, 12.6, sh, 0.25); m.panel(*F, s - 0.95, s + 0.95, 6.4, 12.2, win, 0.45); m.panel(*F, s - g / 2 - 0.55, s - g / 2 + 0.55, 4, 16.4, sh, 0.5); m.panel(*F, s - 0.9, s + 0.9, 0.8, 2.6, win, 0.45)
    for v0, v1 in ((82, 147), (-162, -98)):
        q = m.box(21, 66, v0, v1, 0, 20.4, st, rf); m.cornice(q, 17, 1.2, 1, sh); m.hip(52, 66, v0 + 1, v1 - 1, 20.4, 25.4, tile); m.box(24, 50, v0 + 3, v1 - 3, 20.4, 24.2, st, rf); m.box(31, 44, v0 + 24, v1 - 24, 24.2, 25.6, gl, gl); F = (q[1], q[2]); L = v1 - v0
        m.panel(*F, 0, L, 3.2, 4, sh, 0.45)
        for k in range(8): s = 1.5 + (L - 3) * (k + 0.5) / 8; m.panel(*F, s - 1.3, s + 1.3, 6.4, 12.2, win, 0.45); m.panel(*F, s - 1.7, s + 1.7, 12.6, 13.4, sh, 0.6)
        for k in range(9): s = 0.8 + (L - 1.6) * k / 8; m.panel(*F, s - 0.7, s + 0.7, 4, 17, sh, 0.5)
    # the Great Hall behind its front of 1902: three arches between four pairs of columns, each pair carrying a pile of uncarved stone
    q = m.box(22, f, c - 33.5, c + 33.5, 0, 28.6, st, False); m.parapet(q, 27.6, 1.2, 1, st, rf); m.hip(25, 52, c - 31, c + 31, 28, 32.6, rf, 11); F = (q[1], q[2])
    m.cornice(q, 3.2, 0.6, 0.35, sh); m.cornice(q, 19.4, 1.7, 1.2, sh); m.cornice(q, 26.8, 0.9, 0.8, sh)
    for k in range(17): m.box(f - 0.4, f + 1.1, c - 32 + 4 * k - 0.45, c - 32 + 4 * k + 0.45, 27.7, 29.4, sh)      # the cresting
    for s in (15.4, 33.5, 51.6):
        m.arch(*F, s, 12, 3.2, 18.6, sh, 0.3, n=14); m.arch(*F, s, 8.7, 3.2, 16.6, win, 0.6, n=14); m.panel(*F, s - 4.35, s + 4.35, 11.2, 11.9, st, 0.8); [m.panel(*F, s + d - 0.17, s + d + 0.17, 3.2, 15.6, st, 0.8) for d in (-1.5, 1.5)]
    m.panel(*F, 31.6, 35.4, 3.2, 9, (150, 124, 84), 0.9)
    for k in range(4):
        v = c - 28 + 18.67 * k; m.box(f, f + 4, v - 4, v + 4, 0, 5.6, st); m.box(f, f + 3.8, v - 3.9, v + 3.9, 18.6, 23.4, st, sh); m.cornice(rect(f, f + 3.8, v - 3.9, v + 3.9), 22.2, 1.1, 0.7, sh)
        for d in (-2.3, 2.3): m.column(f + 2.4, v + d, 1.05, 5.6, 18.6, st, 12)
        m.box(f + 0.2, f + 3.4, v - 3.2, v + 3.2, 23.4, 26, sh); m.box(f + 0.3, f + 3, v - 2.5, v + 2.5, 26, 28.4, st); m.box(f + 0.5, f + 2.6, v - 1.7, v + 1.7, 28.4, 30.4, sh)
    for k in range(7): m.box(f, 74 - 2.1 * k, c - 24 + 1.4 * k, c + 24 - 1.4 * k, 0, 0.46 * (k + 1), (206, 202, 194) if k % 2 else (192, 188, 180))   # the steps
    m.best((1, -0.28), (46, c), 120, 66)


@nyc('Washington Square Arch', -73.99711, 40.73124, -29, (0.9, -1.1))                                        # v runs up Fifth Avenue
def wsarch(m):
    st, sh, dk = (240, 236, 224), (216, 209, 193), (190, 182, 166); W, D = 8.65, 3.6
    m.cut(sbox(-W, 0, W, 18).difference(arched(0, 9.14, -1, 14.33, n=20)), -D, D, st, sh)
    for u0, u1 in ((-W, -4.57), (4.57, W)): m.foot.append(rect(u0, u1, -D, D)); m.box(u0 - 0.35, u1 + 0.35, -D - 0.35, D + 0.35, 0, 1.6, sh)
    r = rect(-W, W, -D, D); m.cornice(r, 14.95, 0.45, 0.35, sh); m.cornice(r, 17.4, 0.6, 0.7, sh); m.cornice(r, 18, 0.55, 1.25, st); m.cap(r, 18.55, sh)
    a = m.box(-W + 0.5, W - 0.5, -D + 0.5, D - 0.5, 18, 22, st, sh); m.cornice(a, 21.7, 0.6, 0.55, st); m.cap(a, 22.3, sh)
    for F, G in ((((-W, -D), (W, -D)), ((-W + 0.5, -D + 0.5), (W - 0.5, -D + 0.5))), (((W, D), (-W, D)), ((W - 0.5, D - 0.5), (-W + 0.5, D - 0.5)))):
        d, f = m._on(*F); n = 20                                                                               # the ring of the arch, and the great eagle on its keystone
        for i in range(n):
            t0, t1 = math.pi * i / n, math.pi * (i + 1) / n; P = lambda R, t: f(W + R * math.cos(t), 9.76 + R * math.sin(t), 0.35); m.face([P(4.57, t0), P(5.35, t0), P(5.35, t1), P(4.57, t1)], sh)
        for s0, s1 in ((0, W - 4.57), (W + 4.57, 2 * W)):
            m.panel(*F, s0, s1, 9.2, 9.9, sh, 0.35); m.panel(*F, s0 + 0.55, s1 - 0.55, 10.3, 14.6, sh, 0.2); m.disc_on(*F, (s0 + s1) / 2, 12.9, 1.15, dk, 0.4); m.disc_on(*F, (s0 + s1) / 2, 12.9, 0.75, st, 0.5); m.panel(*F, (s0 + s1) / 2 - 1.1, (s0 + s1) / 2 + 1.1, 10.7, 11.4, dk, 0.4)
        for sg in (-1, 1): m.face([f(W + sg * 5.5, 14.5, 0.25), f(W + sg * 5.5, 11.6, 0.25), f(W + sg * 4.4, 13.4, 0.25), f(W + sg * 2.6, 14.5, 0.25)], dk)        # Fame and Peace in the corners
        for k in range(17): m.disc_on(*F, 0.9 + (2 * W - 1.8) * k / 16, 16.4, 0.42, dk if k % 2 else sh, 0.4, 8)
        m.panel(*F, W - 0.75, W + 0.75, 13.6, 16, dk, 0.9); m.face([f(W - 2, 17, 0.8), f(W - 0.5, 15.4, 0.8), f(W + 0.5, 15.4, 0.8), f(W + 2, 17, 0.8), f(W, 16.6, 0.8)], sh)
        L = 2 * W - 1; m.panel(*G, 0.4, 3, 19.2, 21.3, sh, 0.2); m.panel(*G, L - 3, L - 0.4, 19.2, 21.3, sh, 0.2); m.panel(*G, 3.6, L - 3.6, 19.2, 21.3, sh, 0.15); [m.panel(*G, 4.4, L - 4.4, z, z + 0.3, dk, 0.3) for z in (19.6, 20.15, 20.7)]
    for u in (-6.6, 6.6): m.box(u - 1, u + 1, D, D + 1, 0, 3.6, sh); m.rev(u, D + 0.6, [(0.55, 3.6, dk), (0.75, 6, dk), (0.4, 7.4, dk), (0.36, 8.2, dk), (0, 8.5, dk)], 8)          # Washington twice, on the Fifth Avenue side
    m.best((0.18, -1), (0, 0), 34, 72)


@nyc('Cathedral of St. John the Divine', -73.9619, 40.8036, -29)                                              # u runs from the front on Amsterdam Avenue (u = -83) to the apse, v north
def stjohn(m):
    st, sh, lt, rf, dome, dk, win = (206, 190, 164), (180, 164, 138), (222, 210, 188), (156, 130, 114), (124, 104, 96), (112, 114, 110), (72, 74, 88)
    G = 5.3; Z = lambda z: z - G; A = 21.2
    # the nave: a steep roof over two tiers of aisles, with buttresses and pinnacles every nine metres
    m.box(-66, 6, 1.5, 41, 0, Z(35), st, rf); m.box(-66, 6, 5, 37.4, Z(35), Z(43.6), st, rf); m.box(-66, 6, 10.3, 32.1, Z(43), Z(48), st, False); m.gable(-82, 6, 10.3, 32.1, Z(48), Z(59.4), rf, st, 'u', 0.5)
    for k in range(7):
        u = -57.5 + 9 * k; big = k % 2
        for sg in (-1, 1):
            v = A + sg * 18.2; a, b = sorted((v + sg * 3.6, v - sg * 1.8)); m.box(u - 1, u + 1, a, b, 0, Z(44 if big else 41.5), sh); m.box(u - 1.1, u + 1.1, v - 1.1, v + 1.1, Z(41), Z(48), st); m.spire(u, v, 1.5, Z(48), Z(53.6 if big else 50.5), sh)
            m.face([(u, v - sg * 1, Z(47)), (u, v - sg * 7.6, Z(47.6)), (u, v - sg * 7.6, Z(43.6)), (u, v - sg * 1, Z(43.6))], sh)
    for p, q, w in (((-62, 1.5), (6, 1.5), 0), ((6, 41), (-62, 41), 0), ((-62, 5), (6, 5), 1), ((6, 37.4), (-62, 37.4), 1)):
        for k in range(7):
            s = 9 * (k + 0.5) + (0 if p[0] < 0 else 5) - 4.5
            if s > 2: [m.arch(p, q, s + d, 2.2, Z(37) if w else 10, Z(42.6) if w else 26, win, pointed=True) for d in (-1.6, 1.6)]
    # the crossing under its tiled dome (put up in 1909 to last ten years)
    m.box(5, 41.5, 1.5, 41, 0, Z(38), st, rf); m.rev(23.4, A, [(20.2, Z(37), st), (20.2, Z(46), sh), (20.6, Z(46), sh), (20.6, Z(47), dome), (18, Z(50.2), dome), (14, Z(53.4), dome), (9, Z(55.6), dome), (4, Z(56.5), dome), (0.1, Z(56.8), dome)], 32)
    for u, v in ((7.5, 4), (39.5, 4), (7.5, 38.4), (39.5, 38.4)): m.box(u - 2.4, u + 2.4, v - 2.4, v + 2.4, 0, Z(41), st, rf)
    m.box(8, 40, 41, 60, 0, 10, st, (232, 232, 228)); m.box(17.5, 36.5, -33, 2, 0, Z(21.7), st, (232, 232, 228)); m.windows((36.5, -33), (36.5, 0), (3,), 2, 8, 5, win, arched=True)
    m.arch((41.5, 1.5), (5, 1.5), 18, 24, Z(22), Z(38), sh, 0.2, n=14)
    # the choir and apse, and the ring of chapels round them
    m.box(41, 66, 3.6, 38.8, 0, Z(41), st, False); m.gable(41, 66, 3.6, 38.8, Z(41), Z(52.6), dk, st, 'u', 0.4)
    N = 10; R = [(66 + 17.4 * math.sin(math.pi * k / N), A - 17.6 * math.cos(math.pi * k / N)) for k in range(N + 1)]
    for p, q in zip(R, R[1:]):
        m.face([(*p, 0), (*q, 0), (*q, Z(41)), (*p, Z(41))], st); m.face([(*p, Z(41)), (*q, Z(41)), (66, A, Z(52.6))], dk); m.arch(p, q, math.dist(p, q) / 2, 2.6, Z(25), Z(39), win, pointed=True); m.box(p[0] - 0.8, p[0] + 0.8, p[1] - 0.8, p[1] + 0.8, 0, Z(43.4), sh)
    ring = unary_union([Point(66, A).buffer(24), sbox(42, A - 24, 66, A + 24)] + [Point(66 + 26.5 * math.sin(math.radians(a)), A - 26.5 * math.cos(math.radians(a))).buffer(6.3) for a in (4, 32, 61, 90, 119, 148, 176)] + [sbox(46, A - 33, 62, A - 20), sbox(46, A + 20, 62, A + 32)]).simplify(0.35)
    q = ccw(list(ring.exterior.coords)[:-1]); m.prism(q, 0, Z(22.4), st, dk); m.cornice(q, Z(21.4), 1, 0.5, sh); m.allround(q, (5,), 1.6, 8.5, 2.6, win, margin=0.4, arched=True, least=3)
    # the west front: five portals, the rose, the south tower as far as it has got and the stub of the north one
    w, e, S, T, N1 = -84, -64, -8.4, A - 12.6, A + 12.6; F = ((w, 51), (w, S)); L = 51 - S; K = 51 - A
    m.box(w, e, S, T, 0, Z(61.3), st, sh); m.box(w, e, N1, 51, 0, Z(50.8), st, sh); m.box(w, e, T, N1, 0, Z(49.3), st, False); m.face([(w, T, Z(49.3)), (w, N1, Z(49.3)), (w, A, Z(60.4))], st); m.gable(w, e, T, N1, Z(49.3), Z(60), rf, st, 'u')
    for u, v in ((w + 1.6, S + 1.6), (e - 1.6, S + 1.6), (w + 1.6, T - 1.6), (e - 1.6, T - 1.6)): m.box(u - 1.7, u + 1.7, v - 1.7, v + 1.7, Z(55), Z(66.6), st); m.spire(u, v, 1.4, Z(66.6), Z(69), sh)
    for v in (S + 5.6, S + 8.4, S + 11.2): m.box(w, w + 1, v - 0.6, v + 0.6, Z(61), Z(64.4), st)
    for p, q in (F, ((w, S), (e, S)), ((e, S), (e, T))):
        o = K if p == F[0] else 0; mid = (L - (T - S) / 2) if p == F[0] else math.dist(p, q) / 2
        for d in (-1.8, 1.8): m.arch(p, q, mid + d, 2.4, Z(51.2), Z(59.6), win, pointed=True)
        for d in (-4.5, -1.6, 1.6, 4.5): m.arch(p, q, mid + d, 1.6, Z(41), Z(46.6), win, pointed=True)
    for d in (-4.5, -1.6, 1.6, 4.5): m.arch(*F, (51 - N1) / 2 + d, 1.6, Z(41) - 4, Z(46.6) - 4, win, pointed=True)
    for z, h in ((14.6, 0.9), (22.2, 0.8), (40.6, 0.8), (44.2, 0.7)): m.panel(*F, 0, L, z, z + h, sh, 0.7)
    for z in (Z(56), Z(60.2)): m.panel(*F, 51 - T, L, z, z + 0.8, sh, 0.7)
    m.arch(*F, K, 14, 22.6, 41, sh, 0.5, pointed=False, n=16); m.disc_on(*F, K, 32.4, 6.3, lt, 0.8, 24); m.disc_on(*F, K, 32.4, 5.6, win, 0.95, 24); d0, f0 = m._on(*F)
    for k in range(12): t = math.pi * k / 6; m.face([f0(K + 1.5 * math.cos(t) - 0.16 * math.sin(t), 32.4 + 1.5 * math.sin(t) + 0.16 * math.cos(t), 1.1), f0(K + 5.6 * math.cos(t) - 0.16 * math.sin(t), 32.4 + 5.6 * math.sin(t) + 0.16 * math.cos(t), 1.1), f0(K + 5.6 * math.cos(t) + 0.16 * math.sin(t), 32.4 + 5.6 * math.sin(t) - 0.16 * math.cos(t), 1.1), f0(K + 1.5 * math.cos(t) + 0.16 * math.sin(t), 32.4 + 1.5 * math.sin(t) - 0.16 * math.cos(t), 1.1)], lt)
    m.disc_on(*F, K, 32.4, 1.5, lt, 1.2, 12)
    for d in (-10.4, 10.4): m.arch(*F, K + d, 3.8, 24, 36, win, 0.5, pointed=True)
    for s, wd, z1, zg in ((K, 13, 19.5, 27.6), (8, 11, 14.8, 21), (L - 8, 11, 14.8, 21), (K - 11.4, 6.4, 11, 0), (K + 11.4, 6.4, 11, 0)):
        if zg: m.face([f0(s - wd / 2 - 1, z1 - wd * 0.45, 2.4), f0(s + wd / 2 + 1, z1 - wd * 0.45, 2.4), f0(s, zg, 2.4)], lt); m.face([f0(s - wd / 2 - 1, z1 - wd * 0.45, 2.4), f0(s, zg, 2.4), f0(s, zg, 0), f0(s - wd / 2 - 1, z1 - wd * 0.45, 0)], sh); m.face([f0(s + wd / 2 + 1, z1 - wd * 0.45, 2.4), f0(s, zg, 2.4), f0(s, zg, 0), f0(s + wd / 2 + 1, z1 - wd * 0.45, 0)], sh)
        o = 2.7 if zg else 0.6; [m.arch(*F, s, wd * k, 1.5, z1 - wd * (1 - k) / 2, c, o + 0.25 * i, n=12) for i, (k, c) in enumerate(((1, sh), (0.84, lt), (0.68, sh), (0.54, (92, 72, 58))))]
    for s in (0.9, 15, K - 7.6, K + 7.6, L - 16.4, L - 0.9):
        a, b = f0(s, 0, 0)[:2], None; m.box(w - 3, w, a[1] - 1, a[1] + 1, 0, 22, st); m.spire(w - 1.5, a[1], 1.6, 22, 28, sh); m.box(w - 1.6, w, a[1] - 0.9, a[1] + 0.9, 22, 41, st); m.spire(w - 0.8, a[1], 1.2, 41, 45, sh)
    for k in range(4): m.box(w - 11 + 1.8 * k, w, S - 1, 52, 0, 0.36 * (k + 1), (200, 194, 182))
    m.best((-1, -0.5), (-40, A), 135, 64)


@nyc('Oculus', -74.011446, 40.711497, -38.3)                                                                  # u runs along the skylight, v across; every number off the 2017 survey, flown after it opened (the 2014 one shows it half built)
def oculus(m):
    wh, lo, gl, sky = (250, 251, 251), (222, 227, 231), (150, 172, 186), (120, 150, 172); c = 4
    US = (-50, -44, -38, -32, -26, -20, -14, -8, -2, 4, 10, 16, 22, 28, 34, 40, 46, 50); ZS = (9.5, 17.2, 23, 27.2, 31, 33, 35.2, 36.3, 37, 37, 36.4, 34.6, 32.6, 29.4, 26, 21.6, 15.6, 10)
    UP = (15, 20, 22, 24, 27, 30, 33, 36.5, 39, 41.5, 44, 47, 50.5, 53.3, 55.5, 58, 61, 62); DN = (-33, -34, -33, -31, -29, -27.5, -26, -23.5, -21.5, -20, -18, -16, -14.5, -13, -11.5, -10, -8, -7)   # how far out the ribs of either wing reach
    def at(T, u):
        for i in range(len(US) - 1):
            if u <= US[i + 1]: k = (u - US[i]) / (US[i + 1] - US[i]); return T[i] + (T[i + 1] - T[i]) * k
        return T[-1]
    half = lambda u: 14.6 * (1 - min(1, abs(u) / 50.5) ** 3.2) ** 0.5
    def hull(u, sg):                                                                                          # from the pavement up the outside of the hall and in to the skylight
        h, z = max(half(u), 4.2), at(ZS, u) - 1.4; return [(u, c + sg * (4 + (h - 4) * a), z * b) for a, b in ((1, 0), (1, 0.3), (0.95, 0.5), (0.82, 0.68), (0.58, 0.84), (0.28, 0.95), (0, 1))]
    N = 48; P = [-49 + 98 * k / N for k in range(N + 1)]
    for sg in (-1, 1):
        H = [hull(u, sg) for u in P]
        for a, b in zip(H, H[1:]): [m.face([a[i], b[i], b[i + 1], a[i + 1]], gl) for i in range(6)]
        for u, h in zip(P, H):
            for i in range(6): p, q = h[i], h[i + 1]; o = lambda x: (x[0], x[1] + sg * 0.5, x[2] + 0.3); m.rod(o(p), o(q), 0.95, 1.3, wh, False)
            z = at(ZS, u); t = at(UP, u) if sg > 0 else at(DN, u); r = c + sg * 4; L = abs(t - r); m.rod((u, r - sg * 0.6, z - 0.9), (u, t, z + 0.76 * L - 0.3), (0.95, 0.7), (2.6, 0.7), wh)
        m.rod((P[0], c + sg * 4, at(ZS, P[0])), (P[0] + 0.1, c + sg * 4, at(ZS, P[0])), 1.4, 1.4, wh)
        for a, b in zip(P, P[1:]): m.rod((a, c + sg * 4, at(ZS, a) - 0.2), (b, c + sg * 4, at(ZS, b) - 0.2), 1.5, 1.8, wh, False)
    for i, (a, b) in enumerate(zip(P, P[1:])): m.face([(a, c - 3.6, at(ZS, a) - 0.6), (b, c - 3.6, at(ZS, b) - 0.6), (b, c + 3.6, at(ZS, b) - 0.6), (a, c + 3.6, at(ZS, a) - 0.6)], sky if i % 2 else gl)
    for u in (P[0], P[-1]): h = [hull(u, 1), hull(u, -1)]; m.face([*h[0], *h[1][::-1]], gl)
    m.foot.append(ccw([(u, c + half(u)) for u in P] + [(u, c - half(u)) for u in P[::-1]]))
    m.best((0.35, 1), (0, c + 4), 118, 64)


@nyc('Brooklyn Bridge', -73.996286, 40.705675, -46.8)                                                         # u runs from Manhattan to Brooklyn, 0 is mid-river; heights over the water
def bbridge(m):
    st, sh, dk, steel, cab, road = (212, 190, 160), (188, 166, 136), (150, 134, 114), (184, 156, 128), (206, 200, 190), (120, 116, 112)
    T, H, A = 243.2, 83.4, 284; V = (-12.9, -3.7, 3.7, 12.9)
    def deck(u): a = abs(u); return 46 - 4 * (a / T) ** 2 if a <= T else 42 - 9 * (a - T) / A
    def cable(u): a = abs(u); return 47.6 + 33.6 * (a / T) ** 2 if a <= T else 81.2 - 0.3584 * (a - T) + 0.00048 * (a - T) ** 2
    for sg in (-1, 1):                                                                                         # the granite towers: two pointed arches over the roadways
        t = sg * T; g = sbox(-20.6, 40, 20.6, 79).difference(unary_union([arched(s, 10.3, 41.8, 77.2, True) for s in (-8.6, 8.6)]))
        m.box(t - 9, t + 9, -21.5, 21.5, 0, 24, st, sh); m.box(t - 8.4, t + 8.4, -21, 21, 24, 40, st, sh); m.cut(g, t - 7.4, t + 7.4, st, sh, 'u'); m.foot.append(rect(t - 9, t + 9, -21.5, 21.5))
        for v in (-20, 0, 20): m.box(t - 9, t + 9, v - 2.2, v + 2.2, 24, 74, st, sh)                              # the buttresses
        m.box(t - 8, t + 8, -21.4, 21.4, 77.6, 79.2, sh); m.box(t - 8.8, t + 8.8, -22, 22, 79.2, H, st, (200, 184, 160)); m.box(t - 9.4, t + 9.4, -22.6, 22.6, 81, 82, sh); m.cornice(rect(t - 9, t + 9, -21.5, 21.5), 23.4, 1.2, 0.5, sh)
        m.box(t - 0.15, t + 0.15, -0.15, 0.15, H, 92, cab); m.box(t, t + 5, -0.1, 0.1, 88.4, 91.4, (196, 60, 60))
    E = [-T - A + (2 * T + 2 * A) * k / 64 for k in range(65)]
    for a, b in zip(E, E[1:]):
        za, zb = deck(a), deck(b)
        for v0, v1, d0, d1, c in ((-13.1, 13.1, -1.4, 0, road), (-2.6, 2.6, 2.6, 3.2, (176, 142, 104))):               # the roadway, and the boardwalk raised over its middle
            m.loft([(a, v0), (b, v0), (b, v1), (a, v1)], lambda p: deck(p[0]) + d0, [(a, v0), (b, v0), (b, v1), (a, v1)], lambda p: deck(p[0]) + d1, c)
            m.face([(a, v0, za + d1), (b, v0, zb + d1), (b, v1, zb + d1), (a, v1, za + d1)], c); m.face([(a, v0, za + d0), (b, v0, zb + d0), (b, v1, zb + d0), (a, v1, za + d0)], dk)
        for v in V:                                                                                             # the stiffening trusses
            m.rod((a, v, za + 4.6), (b, v, zb + 4.6), 0.7, 0.7, steel, False); m.rod((a, v, za - 1), (b, v, zb - 1), 0.7, 0.9, steel, False); m.rod((a, v, za), (a, v, za + 4.6), 0.5, 0.5, steel, False)
            if abs(v) > 5: m.rod((a, v, za), (b, v, zb + 4.6), 0.4, 0.4, steel, False); m.rod((a, v, za + 4.6), (b, v, zb), 0.4, 0.4, steel, False)
    C = [T * k / 14 for k in range(-14, 15)]; D = [T + 150 * k / 7 for k in range(8)]
    for v in V:
        for L in (C, D, [-x for x in D]):
            for a, b in zip(L, L[1:]): m.rod((a, v, cable(a)), (b, v, cable(b)), 1.1, 1.1, cab, False)
        if abs(v) < 5: continue
        for k in range(-26, 27):                                                                               # the hangers, and the stays that fan out from the towers across them
            u = 9 * k
            if cable(u) > deck(u) + 5: m.rod((u, v, deck(u) + 4), (u, v, cable(u)), 0.32, 0.32, cab, False)
        for sg in (-1, 1):
            for k in range(1, 13): u = sg * (T + 9 * k + 4); m.rod((u, v, deck(u) + 4), (u, v, max(cable(u), deck(u) + 4.5)), 0.32, 0.32, cab, False)
            for k in range(2, 11): [m.rod((sg * T, v, 79.6), (sg * T + d * 12 * k, v, deck(sg * T + d * 12 * k) + 4.4), 0.32, 0.32, cab, False) for d in (-1, 1)]
    for sg in (-1, 1): t = sg * (T + A); m.box(min(t, t + sg * 22), max(t, t + sg * 22), -18, 18, 0, 32, st, road)      # the anchorages
    m.foot.append(rect(-T, T, -13, 13)); m.best((0.72, -1), (40, 0), 520, 68)


@nyc('The Dakota', -73.97603, 40.77655, -29)                                                                  # u runs to Central Park West (u = 10), 72nd Street is at v = -15
def dakota(m):
    br, tr, rf, win, cop = (216, 188, 134), (160, 128, 96), (104, 102, 106), (78, 78, 86), (118, 122, 122)
    G = 1.5; e, t, u0, u1, v0, v1 = 32, 39.5, -53, 10, -15, 51; o, y = rect(u0, u1, v0, v1), rect(-25.5, -18, 5, 28)
    m.foot.append(ccw(o)); m.loft(ccw(o), 0, ccw(o), e, br); m.loft(ccw(y), 0, ccw(y), t, br)
    i = rect(u0 + 4.5, u1 - 4.5, v0 + 4.5, v1 - 4.5); m.loft(ccw(o), e, ccw(i), t, rf); m.cap(ccw(i), t, cop, [ccw(y)]); m.cap(ccw(y), 3, (170, 164, 154))
    for z, h, d in ((4.6, 0.6, 0.4), (9.6, 0.5, 0.35), (22.4, 0.5, 0.35), (30.9, 1.1, 1)): m.cornice(o, z, h, d, tr)
    m.allround(o, (0.8,), 1.8, 3.2, 4.1, win, margin=3); m.allround(o, (5.6,), 1.7, 3.2, 4.1, win, margin=3, arched=True); m.allround(o, (10.8, 14.8, 18.8, 23.4, 27.2), 1.4, 2.6, 4.1, win, margin=3)
    def gab(p, q, s, w, z, back, out=0.5, rows=((33, 3), (36.8, 2), (40.4, 1))):                                  # a tall gable flush with the wall, its slate roof running back to the ridge
        d, f = m._on(p, q); k = w / 2
        m.face([f(s - k, 0, out), f(s + k, 0, out), f(s + k, e, out), f(s - k, e, out)], br) if out > 0.6 else None
        m.face([f(s - k, e - 1, out), f(s + k, e - 1, out), f(s + k, e + 1, out), f(s, z, out), f(s - k, e + 1, out)], br)
        for sg in (-1, 1):
            m.face([f(s + sg * k, e + 1, out), f(s, z, out), f(s, z - 0.4, -back), f(s + sg * k, e + 1, -back)], rf); m.face([f(s + sg * k, 0 if out > 0.6 else e - 1, out), f(s + sg * k, e + 1, out), f(s + sg * k, e + 1, -2), f(s + sg * k, 0 if out > 0.6 else e - 1, -2)], br)
            m.face([f(s + sg * k, e + 1, out + 0.35), f(s, z + 0.5, out + 0.35), f(s, z - 0.7, out + 0.35), f(s + sg * (k - 0.9), e + 1, out + 0.35)], tr)
        for zz, n in rows: [m.arch(p, q, s + (j - (n - 1) / 2) * 2.7, 1.4, zz, zz + 2.8, win, out + 0.4) for j in range(n)]
        if out > 0.6: [m.windows(f(s - k, 0, out)[:2], f(s + k, 0, out)[:2], (zz,), 1.4, 2.6, 3.2, win, 1.2) for zz in (10.8, 14.8, 18.8, 23.4, 27.2)]
        m.spire(*f(s, 0, out - 0.4)[:2], 0.5, z, z + 3, tr)
    So, Ea, No, We = ((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))
    gab(*Ea, 8.5, 14, 45.5, 60); gab(*Ea, 57.5, 13, 44, 60); gab(*So, 32, 14, 44.5, 21); gab(*No, 31, 14, 43, 20, 3); gab(*We, 8.5, 13, 44.5, 3); gab(*We, 57.5, 13, 45, 3)
    m.arch(*So, 32, 5.4, 0, 9, (52, 46, 44), 0.9); m.arch(*So, 32, 7, 0, 10, tr, 0.7)                               # the gateway on 72nd Street
    m.box(-2, 10.6, 11, 23, e - 1, 36, br, rf); m.hip(-2.5, 11, 10.5, 23.5, 36, 47.5, rf, 5); m.windows((10.6, 11), (10.6, 23), (33,), 1.4, 2.4, 2.8, win, 1.5)     # the pavilion over the park
    m.box(-14, -4, 13, 21, t, 44.8, br, rf); m.hip(-13, -5, 13, 21, 44.8, 48, rf, 3)
    for u in (0, -43): m.rev(u, v0 - 0.4, [(0.5, 4.4, tr), (2.5, 8, br), (2.5, 34.4, tr), (2.9, 34.4, tr), (2.9, 35.2, rf), (2.2, 37.6, rf), (0.6, 39.4, rf), (0, 43, tr)], 12); [m.panel(p, q, 0.25, 1.05, z, z + 2.6, win, 0.12) for p, q in list(zip(disc(u, v0 - 0.4, 2.5, 12), disc(u, v0 - 0.4, 2.5, 12)[1:]))[5:] for z in (10.8, 14.8, 18.8, 23.4, 27.2, 31)]
    for p, q, S in ((*So, (20, 45)), (*Ea, (21, 45)), (*No, (12, 20, 43, 52)), (*We, (22, 44))):                        # dormers in the slates
        d, f = m._on(p, q)
        for s in S: a, b, c2 = f(s - 1.2, e + 1, -0.4), f(s + 1.2, e + 1, -0.4), f(s, 38.6, -0.4); g, h = f(s + 1.2, 36.4, -0.4), f(s - 1.2, 36.4, -0.4); m.face([a, b, g, c2, h], br); m.panel(p, q, s - 0.65, s + 0.65, e + 1.6, 36, win, -0.1); k = f(s, 38.6, -4); m.face([h, c2, k], rf); m.face([g, c2, k], rf); m.face([a, h, f(s - 1.2, 36.4, -3)], br); m.face([b, g, f(s + 1.2, 36.4, -3)], br)
    for u, v in ((-41, 41), (-27, 46), (-11, 40), (-7, 41), (-4, -6), (4, -6), (-41, 1), (-34, -9), (-12, -9), (-24, -6)): m.box(u - 0.8, u + 0.8, v - 1.4, v + 1.4, t - 2, 46.4, tr)     # the chimneys
    m.best((0.75, -1), (-16, 12), 88, 66)


@tower('40 Wall Street', -74.00966, 40.70695, -36.5)                                                          # Wall Street is at v = -30, Pine Street at v = 30; heights from the 2017 LiDAR
def wall40(m):
    lm, br, sh, win, sp, cop, rf = (214, 206, 190), (208, 190, 162), (186, 168, 140), (82, 86, 92), (164, 148, 124), (122, 162, 146), (172, 166, 156)
    def blk(u0, u1, v0, v1, z0, z1, c=br, base=0.0, skip=()):
        r = m.box(u0, u1, v0, v1, z0, z1, c, rf); m.cornice(r, z1 - 1, 1, 0.35, sh)
        for i, (p, q) in enumerate(zip(r, r[1:] + r[:1])):
            d = math.dist(p, q); n = int((d - 1.6) // 3.3)
            if n > 0 and z1 - max(z0, base) > 6: strips(m, p, q, max(z0, base) + 1, z1 - 2, n, 1.6, win, sp, 3.6, 0.8)
    for u0, u1 in ((-25.5, -8), (5, 19)): blk(u0, u1, -30, -24, 0, 64, base=24); blk(u0 + (2 if u0 < 0 else 0), u1 - (0 if u0 < 0 else 2), -29, -24, 64, 78)      # the pavilions on Wall Street, the front set back between them
    m.box(-8, 5, -30, -24, 0, 31, lm, rf)
    F = ((-25.5, -30), (19, -30)); m.box(-25.6, 19.1, -30.2, -24, 0, 24, lm, rf)
    F = ((-25.6, -30.2), (19.1, -30.2)); m.windows(*F, (12.4, 16.4, 20.2), 1.7, 2.6, 3.4, win, margin=1.2)
    for k in range(8): m.arch(*F, 4 + 5.25 * k, 3.4, 0.6, 9.4, win)
    m.cornice(rect(-25.6, 19.1, -30.2, -24), 10.6, 0.8, 0.4, sh); m.cornice(rect(-25.6, 19.1, -30.2, -24), 23.2, 0.8, 0.4, sh)
    blk(-25.5, 19, -24, -19, 0, 95, base=64); blk(-25.5, -21, -19, -10, 0, 95, base=30)
    for u0, u1, z in ((-50, -13, 45.6), (3, 17, 45.6), (-13, 3, 31.5)): blk(u0, u1, 24, 30, 0, z)                  # Pine Street, stepping up to the shaft
    blk(-50, 17, 20, 24, 0, 85.6, base=46); blk(-50, -21, 7, 20, 0, 99, base=46); blk(-48, -23, 8.5, 16, 99, 107.4); blk(-15, 8, 14, 20, 0, 107.4, base=86); blk(-21, 17, 14, 20, 0, 98, base=86)
    blk(-21, 18.5, -19, 15, 0, 128.8, base=24)
    blk(-17, 13.5, -14, 15.2, 128.8, 204.8); c = (-1.7, 0.6)                                                     # the shaft and, set back on it, the start of the crown
    blk(-14.6, 11.2, -12.4, 13.4, 204.8, 222)
    sq = lambda h: rect(c[0] - h, c[0] + h, c[1] - h, c[1] + h)
    for u, v in ((-15.6, -12.8), (12.2, -12.8), (12.2, 14), (-15.6, 14)): m.box(u - 1.2, u + 1.2, v - 1.2, v + 1.2, 204.8, 211, br); m.loft(rect(u - 1.2, u + 1.2, v - 1.2, v + 1.2), 211, rect(u - 0.1, u + 0.1, v - 0.1, v + 0.1), 214.5, cop)
    P = [(12.9, 222), (12.2, 226.4), (8.6, 230.8), (6.2, 236.5), (4.2, 243.4), (2.9, 250)]                        # the copper pyramid, its slope as scanned
    for (a, z0), (b, z1) in zip(P, P[1:]): m.loft(sq(a), z0, sq(b), z1, cop)
    r = sq(12.5)
    for p, q in zip(r, r[1:] + r[:1]):
        for x in (6, 12.5, 19): m.panel(p, q, x - 0.9, x + 0.9, 222.6, 225.8, win, 0.5)
    m.cap(sq(2.9), 250, cop); m.box(c[0] - 2.1, c[0] + 2.1, c[1] - 2.1, c[1] + 2.1, 250, 258, cop); m.allround(sq(2.1), (251,), 1, 5.4, 1.9, win, margin=0.2, least=3)
    m.loft(sq(2.5), 258, sq(1), 263.5, cop); m.cap(sq(2.5), 258, cop); m.loft(sq(0.9), 263.5, sq(0.15), 282.6, cop); m.cap(sq(0.15), 282.6, cop)
    m.best((0.45, -1), (-6, 0), 0, 0)


@tower('56 Leonard', -74.00640, 40.71773, -29)                                                               # Leonard Street is at v = 12, Church Street at u = 33; the blocks at the top are where the 2017 LiDAR has them
def leonard56(m):
    import random
    rnd = random.Random(56); con, gl, dk, rail = (212, 210, 204), (112, 134, 148), (70, 84, 96), (190, 200, 204)
    def stack(u0, u1, v0, v1, z0, z1, fl, balc=1.5):
        n = max(1, round((z1 - z0) / fl)); f = (z1 - z0) / n; g = rect(u0 + 1.3, u1 - 1.3, v0 + 1.3, v1 - 1.3); m.prism(g, z0, z1 - 0.1, gl)
        for p, q in zip(g, g[1:] + g[:1]):
            d = math.dist(p, q); k = max(1, round(d / 3.2)); [m.panel(p, q, d * i / k + 0.15, d * i / k + d / k * 0.42, z0, z1 - 0.3, dk, 0.12) for i in range(k)]
        for i in range(n + 1):
            z = z0 + i * f; m.box(u0 + 0.7, u1 - 0.7, v0 + 0.7, v1 - 0.7, z - 0.4, z, con)
            if i == n or not balc: continue
            for side in range(4):                                                                              # a balcony or two on every side, never above the last one
                L = (u1 - u0) if side % 2 == 0 else (v1 - v0)
                for _ in range(2 if L > 20 else 1):
                    w = rnd.uniform(4.5, 8.5); a = rnd.uniform(0, max(0.1, L - w)); o = rnd.uniform(0.6, balc)
                    r = [(u0 + a, u0 + a + w, v0 - o, v0 + 0.8), (u1 - 0.8, u1 + o, v0 + a, v0 + a + w), (u0 + a, u0 + a + w, v1 - 0.8, v1 + o), (u0 - o, u0 + 0.8, v0 + a, v0 + a + w)][side]
                    m.box(*r, z - 0.4, z, con)
                    if z > 10: m.box(*r, z, z + 1.05, rail)
    m.box(-6, 22, -19, 7.5, 0, 8, dk, con); m.box(22, 29.5, -19, -2, 0, 8, dk, con)
    stack(-6, 30, -19.5, 8.3, 8, 181, 3.85)
    # the penthouses, floor by floor pushed out of line: the outline from above is the scan's, which floor stands out over which is a guess
    stack(-5.5, 31, -20.4, 9, 181, 185.7, 4.7, 2.2); last = None
    for i in range(11):
        z = 185.7 + 4.95 * i
        while True:
            a, b, c, d, e, f = (rnd.choice((0, 0, 2.6, 4.8)) for _ in range(6))
            if last is None or sum(abs(x - y) > 2 for x, y in zip((a, b, c, d, e, f), last)) >= 4: break
        last = (a, b, c, d, e, f); hi = z + 4.95
        stack(-6 + a, 24 - b, -20.4 + c, (8.6 if hi < 224 else 4) - d, z, hi, 4.95, 0)
        if hi < 237: stack(17, 31 - e * 0.8, -20.4 + f, -8.2 - (2 if hi > 212 else 0), z, hi, 4.95, 0)
        elif hi < 242: stack(14, 28.4, -19.8 + f * 0.5, 1.6, z, hi, 4.95, 0)
        if 224 <= hi < 242: stack(7 + a * 0.5, 21 - b * 0.5, -2, 8.2, z, hi, 4.95, 0)
    stack(-0.6, 16, -19.8, 0, 240.15, 245.2, 5.05, 0)
    m.box(4, 13, -13, -5, 245.2, 248.6, con)
    prof = [(1.2, 0.05), (3.6, 0.5), (4.6, 2), (4.4, 3.8), (3, 5.6), (1, 6.6), (0.05, 6.8)]                       # Anish Kapoor's mirrored bean, squeezed under the corner
    m.rev(27.4, 4, [(r, z, (196, 202, 208)) for r, z in prof], 16)
    m.best((0.75, 1), (12, -6), 0, 0)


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


# ---- put on their right buildings in the audit of 2026-12-24 (see README); none of these has a photo in the app
@nj('Goldman Sachs Tower', -74.034, 40.71305, 0)                                                              # the river is at +u and -v; the crown curves in, in steps
def goldman(m):
    gl, gl2, st, crown, rf = (120, 154, 182), (98, 130, 160), (206, 214, 220), (196, 216, 226), (150, 156, 162)
    T = Polygon([(-12, 26), (10, 25.5), (33, 22), (49.5, 17), (48.5, -10), (43.5, -33), (17, -34.8), (-8, -31), (-17.5, -27), (-17, -4)]).buffer(-7).buffer(7, quad_segs=3)
    R = lambda d: ccw([tuple(p) for p in T.buffer(-d).simplify(0.15).exterior.coords[:-1]])
    m.prism([(-42, 35), (-51, -23.5), (-14, -29), (-9, 27.5)], 0, 37.5, gl2, rf); m.prism([(-39, 31), (-46, -17), (-20, -21), (-14, 26)], 37.5, 43.5, st, rf)      # the west wing
    m.prism([(-41, 48), (-42.5, 35), (-9, 27.5), (33, 22), (58, 17), (60, 32)], 0, 6.5, st, rf); m.box(-9, 30, -43.5, -30, 0, 11.5, st, rf)
    z = 0
    for d, top in ((0, 160), (1.6, 186), (3.6, 210), (6.2, 226)):
        r = R(d); m.prism(r, z, top, gl, rf)
        for k in range(math.ceil((z + 2) / 8.6), int((top - 1) / 8.6) + 1): m.cornice(r, 8.6 * k, 0.7, 0.12, st)
        m.cornice(r, top - 1.4, 1.4, 0.35, st); z = top
    for d, a, b in ((0, 6.5, 158), (3.6, 187, 208)):                                                          # upright metal ribs
        r = R(d)
        for p, q in zip(r, r[1:] + r[:1]):
            L = math.dist(p, q); n = round(L / 6)
            for i in range(n): s = L * (i + 0.5) / n; m.panel(p, q, s - 0.3, s + 0.3, a, b, st, 0.2)
    r, inn = R(9.2), R(11.5); m.loft(r, 226, r, 238, crown); m.loft(inn, 227, inn, 238, crown); m.cap(inn, 227, rf)       # the louvred glass crown, open in the middle
    g = Polygon(r).difference(Polygon(inn)); cx, cy = T.centroid.coords[0]
    for q in (sbox(-99, -99, cx, cy), sbox(cx, -99, 99, cy), sbox(-99, cy, cx, 99), sbox(cx, cy, 99, 99)): m.cap(ccw(list(g.intersection(q).exterior.coords)[:-1]), 238, st)
    m.best((0.75, -1), (10, 0), 330, 66)


@nj('National Newark Building', -74.17078, 40.73668, -27)                                                     # Broad Street is at -u
def natnewark(m):
    st, sh, lt, rf, win = (222, 212, 192), (190, 180, 160), (234, 226, 208), (150, 146, 138), (92, 98, 106)
    U0, U1, V0, V1 = -32, 24.5, -29.5, 26
    m.box(U0, U1, V0, V1, 0, 17, st, rf)                                                                       # five storeys fill the block; above, an H with a light court on each side
    for a in ((U0, -11, V0, V1), (2.5, U1, V0, V1), (-11, 2.5, -17, 9.3)):
        b = m.box(*a, 17, 53, st, rf)
        for p, q in zip(b, b[1:] + b[:1]):
            if math.dist(p, q) > 8: m.windows(p, q, [18.6 + 3.9 * k for k in range(8)], 1.3, 2.3, 2.9, win)
    m.cornice(rect(U0, -11, V0, V1), 51.4, 1.6, 0.6, lt); m.cornice(rect(2.5, U1, V0, V1), 51.4, 1.6, 0.6, lt)
    b = m.box(-26, 20, -18.5, 10.5, 53, 80, st, rf); m.allround(b, [54.6 + 3.9 * k for k in range(6)], 1.3, 2.3, 2.9, win); m.cornice(b, 78.4, 1.6, 0.6, lt)
    b = m.box(-21.5, 13.5, -11.6, 6.6, 80, 106, st, rf); m.allround(b, [81.4 + 3.9 * k for k in range(6)], 1.3, 2.3, 2.8, win); m.cornice(b, 105, 1.4, 0.7, lt)
    m.box(-19.2, 11.2, -9.3, 4.3, 106, 118.5, sh)                                                              # the temple on top: a colonnade, a cornice and a stepped roof
    for i in range(12): [m.column(-20.4 + 32.8 * i / 11, v, 0.7, 106, 118.5, lt, 6) for v in (-10.5, 5.5)]
    for i in range(1, 6): [m.column(u, -10.5 + 16 * i / 6, 0.7, 106, 118.5, lt, 6) for u in (-20.4, 12.4)]
    m.box(-22, 14, -12.1, 7.1, 118.5, 122.4, lt, rf)
    for k in range(7): d = 1.6 + 1.15 * k; m.box(-22 + d * 1.3, 14 - d * 1.3, -12.1 + d, 7.1 - d, 122.4 + 2.5 * k, 122.4 + 2.5 * (k + 1), st, sh)
    m.rod((-4, -2.5, 139.9), (-4, -2.5, 160), 0.5, 0.5, (170, 172, 176))
    F = ((U0, V1), (U0, V0)); L = V1 - V0                                                                      # the banking floor on Broad Street, tall arches between flat piers
    for i in range(7): c = L * (i + 0.5) / 7; m.arch(*F, c, 4.6, 1, 13, win, 0.15)
    for i in range(8): c = 0.7 + (L - 1.4) * i / 7; m.panel(*F, c - 0.7, c + 0.7, 0, 15, lt, 0.7)
    b = rect(U0, U1, V0, V1); m.cornice(b, 15.4, 1.6, 0.8, lt)
    for p, q in ((b[0], b[1]), (b[1], b[2]), (b[2], b[3])): m.windows(p, q, (1.6, 6, 10.6), 1.8, 2.9, 4, win)
    m.best((-1, -0.8), (-4, -2), 215, 66)


@nj('Hudson County Courthouse', -74.0575, 40.73163, 44)                                                       # Newark Avenue is at +u, up the hill: the ground there is some 7 m higher than behind
def courthouse(m):
    st, sh, lt, rf, win, cop = (214, 212, 206), (186, 184, 178), (228, 226, 220), (150, 152, 152), (84, 92, 102), (130, 158, 144)
    b = m.box(-20.6, 20.4, -28.7, 27, 0, 26, st, rf); e = m.box(-24.8, -20.6, -11.6, 10.8, 0, 26, st, rf); f = m.box(20.4, 22, -13, 12.7, 0, 26, st, rf)
    for r in (b, e, f): m.cornice(r, 24, 2, 0.8, lt); m.cornice(r, 11.6, 0.7, 0.35, lt)
    m.box(-18.4, 18.2, -26.5, 24.8, 26, 29.6, sh, rf); m.box(-13, 13, -19, 18, 29.6, 31.4, sh, rf)
    for p, q in ((b[0], b[1]), (b[2], b[3])): m.windows(p, q, (2, 7.4), 1.7, 3, 4.4, win); m.windows(p, q, (13.2, 19.4), 1.7, 3.8, 4.4, win)
    for p, q in (((-20.6, 27), (-20.6, 10.8)), ((-24.8, 10.8), (-24.8, -11.6)), ((-20.6, -11.6), (-20.6, -28.7))): m.windows(p, q, (2, 7.4, 13.2, 19.4), 1.7, 3.2, 4.2, win)
    for p, q in (((20.4, -28.7), (20.4, -13)), ((20.4, 12.7), (20.4, 27))): m.windows(p, q, (8, 13.2, 19.4), 1.7, 3.4, 4.6, win)
    m.box(20.4, 32, -28.7, 27, 0, 6.6, sh, lt); [m.box(32 + 0.9 * k, 32.9 + 0.9 * k, -10, 9.7, 0, 6.6 - 0.9 * (k + 1), lt) for k in range(6)]                    # the terrace and steps
    F = ((22, -13), (22, 12.7)); L = 25.7
    for i in range(5): c = L * (i + 0.5) / 5; m.arch(*F, c, 2.4, 6.6, 11, win, 0.12); m.panel(*F, c - 1, c + 1, 13.4, 17.6, win, 0.12); m.panel(*F, c - 1, c + 1, 19, 22, win, 0.12)
    for i in range(6): m.column(23.3, -13 + 0.9 + (L - 1.8) * i / 5, 0.75, 12.3, 23, lt, 10)                   # a two-storey colonnade over an arched ground floor
    m.box(22, 24.4, -13, 12.7, 6.6, 7.2, lt); m.box(22, 24.3, -13, 12.7, 11.6, 12.3, lt); m.box(22, 24.5, -13, 12.7, 23, 26, lt, rf)
    for i in range(6): c = -13 + 0.9 + (L - 1.8) * i / 5; m.box(22, 24.2, c - 0.8, c + 0.8, 7.2, 11.6, st)
    m.rev(-1.5, -1.5, [(9.6, 29.6, st), (9.6, 32, st), (8.6, 32.2, lt), (8.4, 36, st), (9, 36.2, lt), (8.9, 36.9, lt)] + [(8.4 * math.cos(t), 36.9 + 6.6 * math.sin(t), cop) for t in [math.pi / 2 * k / 7 for k in range(6)]] + [(1.7, 43.6, cop), (1.5, 43.7, lt), (1.4, 46.2, lt), (0, 47.6, cop)], 20)
    m.best((1, -0.55), (0, 0), 92, 62)


@nj('Newark Public Library', -74.17072, 40.74458, -27)                                                        # Washington Street is at +u
def library(m):
    st, sh, lt, rf, win, cop = (224, 214, 194), (194, 184, 164), (236, 228, 212), (158, 154, 146), (84, 92, 100), (138, 128, 112)
    U0, U, V0, V1 = -4, 33, -15.6, 16.6
    m.box(-33, U0, -15, 10, 0, 16.8, sh, rf); m.box(-33, U0, 13.5, 21.5, 0, 17, sh, rf); m.box(-33, -26, 10, 13.5, 0, 16, sh, rf)            # the book stacks behind
    b = m.box(U0, U, V0, V1, 0, 20.6, st, rf); m.box(0, 28, -11.5, 12.5, 20.6, 23.4, cop, rf); m.hip(4, 24, -7.5, 8.5, 23.4, 25.6, (150, 172, 180), 5)
    m.cornice(b, 19, 1.7, 1.3, lt); m.cornice(b, 7.2, 0.8, 0.4, lt); m.cornice(b, 0.8, 0.5, 0.3, lt)
    for p, q in ((b[1], b[2]), (b[0], b[1]), (b[2], b[3])):                                                    # round-arched windows on the main floor, small square ones above and below
        L = math.dist(p, q); n = round(L / 4.6) // 2 * 2 + 1 if p == b[1] else round(L / 4.6)
        for i in range(n):
            c = L * (i + 0.5) / n; mid = p == b[1] and i == n // 2
            m.arch(p, q, c, 3.1, 8.8, 14.7, lt, 0.15); m.arch(p, q, c, 2.3, 9, 14.2, win, 0.25); m.panel(p, q, c - 0.8, c + 0.8, 16, 18, win, 0.12)
            if mid: m.arch(p, q, c, 4.2, 0.2, 6.8, lt, 0.4); m.arch(p, q, c, 2.8, 0.2, 6, (70, 58, 48), 0.5)
            else: m.panel(p, q, c - 0.9, c + 0.9, 2.4, 5.4, win, 0.12)
        for k in range(1, 7): m.panel(p, q, 0, L, k, k + 0.12, sh, 0.05)
    for k in range(4): m.box(U, U + 3.2 - 0.7 * k, -3.6 + 0.4 * k, 4.6 - 0.4 * k, 0, 0.25 * (k + 1), lt)
    m.best((1, -0.6), (12, 0), 74, 62)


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
