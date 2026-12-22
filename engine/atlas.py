#!/usr/bin/env python3
"""THE UNKNEELING — the sculptor of the map. Makes the country the site's map shows, from numbers alone: no painted picture.

The country's courses (the coast, the rivers, the roads, the Steps, the woods) are below, each with the chapter that gives it,
laid out to the story's own distances: DAY of the map's units to a day by ox-cart. The places and the points of interest
come from saga/state/places.json. It raises the land round them (ridged noise for the Greywater, the horse hills, the
hill country, the moor, the fields, the marsh, Calden's rock), lets rain cut it (a droplet erosion), and writes what the
site's live map (engine/site/map.js) stands on, into saga/art/maps/:

  country.bin    the shape of the land and every tree on it (deflated; format below)
  ground.webp    the colour of the bare land in summer (the snow, the light, the water are map.js's, live)
  grain.webp     the fine relief the coarse heights leave out (a grey picture: 128 is level)
  country.webp   the still: the live map's own opening view, photographed (--still). What a reader without scripts or
                 WebGL sees, what stands there while the live map loads, and what a shared link shows
  atlas.json     the numbers the three share: the ground's extent, the water's courses and levels, the opening camera

The names, the road, the markers, the buildings and Darrow are drawn over it by the build and by map.js from places.json,
so a longer road or a move never needs a new sculpture. Run it again when the land itself should change (a coast, a river,
a new wood) or when a new place needs level ground under it, then take the still again.

Usage: python3 engine/atlas.py [--draft] [--preview DIR]     sculpt and write (about four minutes; --draft: under one, rougher)
       python3 engine/atlas.py --still                       photograph the opening view again (after a change to map.js's
                                                             light or its camera; needs node with Playwright's Chromium)
Needs numpy and Pillow (engine/thumbs.py needs Pillow too). The build needs neither: it only copies the files.

country.bin (deflate; little-endian): 'UNKN', uint16 w, h, trees; float32 lowest, highest; then w*h uint16 heights, each row's
differences from its left neighbour (mod 65536), low bytes first and then high bytes; then per tree uint16 x, uint16 y (over the
extent), uint8 kind (0 a pine, 1 a broad tree, 2 a hedge's bush, 3 a bare tree, 4 a length of wall, 5 reeds), uint8 size (over
128), uint8 turn (over a full circle), as seven runs of bytes.
"""
import json
import struct
import subprocess
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site as B  # noqa: E402  (its curves: a course here bends as the drawn map's did)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "saga" / "art" / "maps"
DRAFT = "--draft" in sys.argv

# the ground's extent, in the map's own units (places.json x/y): wider than the 400 x 300 the places live in, so the
# country runs on into the mist on every side
X0, X1, Y0, Y1 = -80.0, 520.0, -90.0, 360.0
PX = 2 if DRAFT else 4                       # fine cells per unit
W, H = int((X1 - X0) * PX), int((Y1 - Y0) * PX)

# the opening view: where the live map's camera stands, and the photograph's (map.js reads it, build_site.py projects with it)
CAMERA = {"at": [220, 117], "dist": 648, "pitch": 48, "yaw": 0, "fov": 27}


# ------------------------------------------------------------ noise
_DIR = np.stack([np.cos(np.arange(256) * np.pi / 128), np.sin(np.arange(256) * np.pi / 128)]).astype(np.float32)
_POOL = ThreadPoolExecutor(4)


def _hash(ix, iy, seed):
    with np.errstate(over="ignore"):
        n = ix.astype(np.int64).astype(np.uint32) * np.uint32(374761393) + iy.astype(np.int64).astype(np.uint32) * np.uint32(668265263) + np.uint32(seed * 974634777 & 0xFFFFFFFF)
        n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
        return n ^ (n >> np.uint32(16))


def _noise(x, y, seed):
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def g(dx, dy):
        a = _hash(xi + dx, yi + dy, seed) >> np.uint32(24)
        return _DIR[0][a] * (fx - dx) + _DIR[1][a] * (fy - dy)
    a, b, c, d = g(0, 0), g(1, 0), g(0, 1), g(1, 1)
    ab, cd = a + (b - a) * u, c + (d - c) * u
    return (ab + (cd - ab) * v) * 1.5


def noise(x, y, seed=0):
    """Gradient noise, about -1 to 1 (a band of rows to each core)."""
    x, y = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32))
    if x.ndim < 2 or x.shape[0] < 64:
        return _noise(x, y, seed)
    cut = np.linspace(0, x.shape[0], 5).astype(int)
    return np.concatenate(list(_POOL.map(lambda k: _noise(x[cut[k]:cut[k + 1]], y[cut[k]:cut[k + 1]], seed), range(4))))


def fbm(x, y, octaves=5, seed=0, gain=.5):
    s, amp, tot = np.zeros(np.broadcast(x, y).shape, np.float32), 1.0, 0.0
    for o in range(octaves):
        s += amp * noise(x * 2 ** o + 17.3 * o, y * 2 ** o - 9.1 * o, seed + o * 31)
        tot += amp
        amp *= gain
    return s / tot


def ridged(x, y, octaves=6, seed=0, gain=.52):
    """Mountain noise: sharp crests, each octave strongest on the crests of the one before."""
    s, amp, tot, prev = np.zeros(np.broadcast(x, y).shape, np.float32), 1.0, 0.0, 1.0
    for o in range(octaves):
        r = 1 - np.abs(noise(x * 2.03 ** o + 5.7 * o, y * 2.03 ** o + 3.3 * o, seed + o * 57))
        r = r * r * prev
        s += amp * r
        tot += amp
        prev = np.clip(r * 1.6, 0, 1)
        amp *= gain
    return s / tot


def cells(x, y, seed=0):
    """How far each point lies from the nearest seam between scattered cells (0 on a seam): cracked mud, broken ground."""
    d1 = np.full(np.broadcast(x, y).shape, 9.0, np.float32)
    d2, gx, gy = d1.copy(), np.floor(x), np.floor(y)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            k = _hash(gx + i, gy + j, seed)
            q = np.hypot(gx + i + .5 + ((k & np.uint32(255)) / np.float32(255) - .5) * .9 - x, gy + j + .5 + ((k >> np.uint32(8) & np.uint32(255)) / np.float32(255) - .5) * .9 - y)
            d2 = np.where(q < d1, d1, np.minimum(d2, q))
            d1 = np.minimum(d1, q)
    return d2 - d1


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def blur(a, r):
    """A quick gaussian: three box blurs."""
    r = max(1, int(round(r)))
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
            c = np.cumsum(p, axis=ax, dtype=np.float64)
            n = a.shape[ax]
            hi, lo = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax), np.take(c, np.arange(0, n), axis=ax)
            a = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return a


def resize(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BICUBIC), np.float32)


# ------------------------------------------------------------ the courses
def points(segs, n=10):
    pts = [B._bez(s, t / n) for s in segs for t in range(n)]
    return np.array(pts + [segs[-1][3]], np.float32)


def along(X, Y, pts, reach=1e9):
    """For every cell: its distance to a course, and how far along the course (0 to 1) the nearest point lies. Cells farther
    than reach from it are left far (a big saving on a small river)."""
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
    best, where = np.full(X.shape, 1e6, np.float32), np.zeros(X.shape, np.float32)
    x, y = X[0], Y[:, 0]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        r = min(reach, 1e9)
        cx = slice(np.searchsorted(x, min(a[0], b[0]) - r), np.searchsorted(x, max(a[0], b[0]) + r))
        cy = slice(np.searchsorted(y, min(a[1], b[1]) - r), np.searchsorted(y, max(a[1], b[1]) + r))
        if cx.start >= cx.stop or cy.start >= cy.stop:
            continue
        px, py, d = X[cy, cx] - a[0], Y[cy, cx] - a[1], b - a
        t = np.clip((px * d[0] + py * d[1]) / max(1e-9, d @ d), 0, 1)
        q = np.hypot(px - t * d[0], py - t * d[1])
        w = best[cy, cx]
        near = q < w
        best[cy, cx] = np.where(near, q, w)
        where[cy, cx] = np.where(near, s[i] + (s[i + 1] - s[i]) * t, where[cy, cx])
    return best, where


def inside(X, Y, poly):
    c = np.zeros(X.shape, bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if yi != yj:
            c ^= ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / (yj - yi) + xi)
        j = i
    return c


def poly_dist(X, Y, poly):
    """Signed distance to a closed outline: negative inside."""
    pts = np.array(list(poly) + [poly[0]], np.float32)
    d, _ = along(X, Y, pts)
    return np.where(inside(X, Y, poly), -d, d)


def wander(pts, amp=.9, seed=5, bends=0, pins=()):
    """A river never runs in one long bend: a small meander laid over its course, none at its ends. bends: how far it swings
    where nothing stands on it (pins: what does)."""
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    n = int(d[-1] / 1.2)
    s = np.linspace(0, d[-1], n)
    q = np.stack([np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])], 1)
    t = np.gradient(q, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    off = fbm(s / 14, s * 0 + .5, 3, seed) * amp * 2.2
    if bends:
        clear = np.min([np.hypot(q[:, 0] - x, q[:, 1] - y) for x, y in pins], axis=0)
        off = off + bends * np.sin(s / 5.4 + 2.6 * fbm(s / 30, s * 0 + 7.5, 2, seed)) * (.6 + .8 * fbm(s / 40, s * 0 + 3.5, 2, seed + 1)) * smooth(9, 24, clear)
    off = off * smooth(0, 14, s) * smooth(0, 14, d[-1] - s)
    return (q + np.stack([-t[:, 1], t[:, 0]], 1) * off[:, None]).astype(np.float32)


# The country's courses, from what the pages say of it (each line names its chapter). x east, y south, like places.json.
# Its scale is the page's too: DAY is a day by ox-cart on a good road. The Wend landing is one from the Steps (Prologue),
# Calden a day and a half on (Ch 3), Coldmere halfway up; Harrow Ford is five on a slow cart and then a barge from the
# landing (Prologue); the hill tracks to the mill took six short winter ones (Ch 6), the walkers' road a day and a half on
# foot (Ch 7), the marsh two and a half with forty people walking (Ch 7), the frozen stream three (Ch 8). What is near is
# drawn larger than that, or it could not be seen: a village, a hold and the hour between Corrach and its river.
DAY = 62
# The Wend comes down out of the north past the marsh, the clans' river line and the ford, and turns west by the landing to
# the sea: the far hold comes round the bend upstream, the high holds walk out of the north, Haskel lies down the river (Ch 10).
WEND = [(404, -140), (394, -90), (380, -48), (373, -14), (366, 14), (360, 36), (357, 54), (359, 70), (366, 79), (368, 87), (362.5, 95), (362, 103),
        (367, 113), (361, 121), (366, 132), (365, 142), (358, 151), (354, 160), (345, 170), (329, 176), (310, 176), (288, 180), (262, 178), (238, 174),
        (216, 176), (196, 171), (176, 168), (158, 171), (138, 167), (118, 171), (98, 179), (78, 182), (56, 191), (36, 196), (0, 204)]
WEST_ARM = [(80, 50), (80, 72), (83, 98), (88, 122), (95, 146), (102, 164), (107, 176)]                   # off the western hills, unnamed
MILL_RIVER = [(262, 42), (267, 54), (271, 64), (273.5, 72), (280, 78.5), (290, 82.5), (300, 84), (306, 86), (309, 91), (310, 99), (314, 106), (324, 110), (336, 109), (348, 105), (362, 102)]
BROOK = [(213, 88), (217, 97), (222.5, 107.5), (226, 115), (224, 123), (218, 129), (209, 131)]              # the slab and the ford (Ch 6)
BECK = [(206, 137), (209, 146), (205, 156), (209, 166), (210, 175)]                                       # the tarn's outflow, Coldmere's mill on it
NORTH_STREAM = [(304, 60), (312, 72), (322, 82), (334, 85), (348, 84), (366, 84)]                         # the dip the north road goes down to (Ch 7)
THORN_STREAM = [(414, 98), (417, 86), (412, 71), (404, 58), (392, 49), (378, 43), (368, 41), (358, 41)]   # the frozen stream, their road (Ch 8)
HUNT_STREAM = [(396, 98), (389, 99.5), (380, 101.5), (372, 101.5), (362, 101)]                            # below the hold (Ch 9)
CALDEN_WATER = [(540, 352), (460, 336), (400, 322), (350, 304), (318, 292), (286, 284), (250, 279), (222, 275), (204, 275.5), (188, 277), (166, 278), (142, 272), (116, 276), (86, 281), (50, 277), (0, 282)]  # Tale 3
STEPS = [(175.5, 102), (175, 99.5), (170, 96.5), (177, 93), (169, 89.5), (177, 86), (170, 82.5), (175, 79.5), (169, 76.5), (168, 72)]
HOLLOWAY = [(176, 104), (177.5, 111), (175, 117), (175, 121), (172.5, 126), (174, 130.5), (172.5, 136), (173, 143), (176, 147.5), (174, 151), (176.5, 156), (176, 168),
            (177, 180), (173, 196), (178, 212), (175, 228), (179, 244), (180, 253)]
RIVER_ROAD = [(350, 157), (339, 168), (326, 171), (310, 171), (288, 175), (262, 173), (246, 169.5), (232, 160), (222, 146), (217, 134), (212, 121.5)]
FAR_BANK = [(326, 171), (318, 152), (312, 132), (305, 114), (303, 98), (305, 89)]                         # the way the carts came up to the mill bridge (Ch 6, 7)
DROVE = [(175, 121), (181, 116.5), (188, 114), (195, 113.6), (202, 111.5), (208, 107.5), (212, 103), (211, 96.5), (204, 91.5), (195, 90), (187, 95), (185, 104), (182, 113), (175, 121)]
SHORE = [(174, 130.5), (179, 124.2), (187, 120.6), (196, 120), (205, 120.4), (212, 121.5)]
LINK = [(202, 111.5), (207, 116), (212, 121.5)]                                                           # where the shore road meets the drove road, and the way forks (Ch 5)
TRACKS = [(212, 121.5), (219, 115.5), (222.5, 107.5), (229, 99), (238, 90), (247, 81), (254, 75.5), (264, 70.5), (274, 72.5), (284, 74), (292, 76), (302, 79.5), (310, 82.5), (313, 88), (312.5, 93)]
NORTH_ROAD = [(313, 88), (319, 86), (325.5, 79), (331, 68), (336, 58), (344, 51.5)]
WALKERS = [(308, 88.6), (292, 89.4), (276, 90.2), (264, 91)]                                              # dead straight west of the bridge (Ch 7)
BRAID = [[(264, 91), (253, 87), (243, 88)], [(264, 91), (254, 92), (242, 97)], [(264, 91), (257, 95), (249, 103)], [(264, 91), (256, 84), (247, 80)]]
HILL_ROAD = [(50, 92), (58, 98), (50, 105), (61, 110), (56, 117), (67, 122), (74, 133)]                   # its last loop above the market town (Tale 1)
CALDEN_ROAD = [(38, 152), (57, 141), (74, 136), (91, 146), (104, 160), (112, 173), (122, 190), (138, 212), (157, 236), (173, 251)]
RIVER_WAY = [(188, 266), (196, 270.5), (212, 271), (234, 273), (268, 277), (300, 283)]                    # the river road below Calden's gate (Tale 3)
MILL_WAY = [(173, 139), (186, 143.5), (198, 146), (208, 144)]                                             # Coldmere's own mill, past the fair-ground (Ch 5)
VALLEY = [(387, 93), (380, 95.5), (373.5, 97.5), (364, 99)]                                               # the hold to the landing (Ch 9, 10)
FARMS = [(232, 167), (250, 164), (268, 168), (288, 169.5), (303, 164), (320, 165), (256, 186), (296, 188), (222, 160)]   # the river farms (Ch 5)
# the Lowmarch's villages: every one has its bell-house (Prologue). Unnamed, as the page leaves them
VILLAGES = [(120, 146), (139, 188), (126, 112), (146, 126), (62, 172), (88, 222), (130, 238), (238, 226), (212, 200), (38, 212), (274, 212), (148, 158)]
TARN_SHORE = [(180, 131.5), (182.4, 126.4), (187, 123.2), (195, 121.8), (204.4, 122.6), (211, 126), (212.6, 131), (210, 136), (203.5, 138.6), (193, 138.4), (185, 136.8)]
COAST = [(-6, -140), (8, -60), (22, -20), (10, 28), (26, 66), (14, 104), (4, 146), (20, 186), (8, 226), (16, 262), (6, 300), (22, 340), (4, 400)]
# the mountains: each crest a line of (x, y, height); one stands over them all, over the House (Ch 5)
CRESTS = [
    [(24, -44, 16), (56, -8, 26), (90, 14, 36), (116, 2, 34), (142, 15, 45), (156, 7, 57), (171, 17, 90), (188, 7, 53), (206, 17, 46), (230, 8, 40), (256, -4, 36), (288, -26, 32), (314, -74, 26)],
    [(90, 14, 36), (84, 40, 18), (76, 58, 7)], [(116, 2, 34), (112, 36, 22), (118, 64, 8)], [(142, 15, 45), (138, 42, 28), (130, 70, 9)],
    [(171, 17, 90), (156, 38, 48), (150, 56, 25), (147, 74, 8)], [(171, 17, 90), (186, 36, 44), (190, 52, 22), (193, 68, 7)], [(171, 17, 90), (169, 38, 58), (167, 54, 33)],
    [(206, 17, 46), (210, 40, 26), (207, 60, 10)], [(230, 8, 40), (238, 34, 22), (234, 54, 9)], [(256, -4, 36), (270, 18, 22), (272, 38, 9)], [(288, -26, 32), (304, 2, 20), (308, 30, 9)],
    [(56, -8, 26), (48, 20, 15), (44, 44, 6)], [(4, -82, 14), (76, -56, 26), (136, -46, 34), (181, -54, 42), (228, -52, 34), (290, -76, 28)],
    [(156, 7, 57), (144, -24, 36), (136, -46, 34)], [(188, 7, 53), (198, -26, 36), (181, -54, 42)],
    [(404, 6, 15), (440, -8, 21), (476, 0, 17), (530, -14, 20)], [(420, -48, 24), (470, -62, 27), (530, -66, 24)],   # the high valleys the high holds came down (Ch 10)
]


def rivers(places, sights):
    """Each river: its points, its half width and its water's level at each, source to mouth. Like the houses they are drawn
    larger than life, so that a phone shows them from the height of the whole country."""
    pins = [(p["x"], p["y"]) for p in places + sights if p["kind"] not in ("river", "region", "forest", "mountains")] + [(369, 90), (371, 118), (368, 124)] + VILLAGES

    def run(course, amp, seed, bends=0):
        return wander(points(B._open_curve([tuple(p) for p in course])), amp, seed, bends, pins)
    wend = run(WEND, .3, 5, 1.5)
    s = np.linspace(0, 1, len(wend))
    fall = lambda t: 4.6 * (1 - t) ** 1.55 + .16
    out = {"wend": (wend, 1.75 + 1.75 * np.sqrt(s), fall(s).astype(np.float32))}

    def level_at(p, of="wend"):
        pts, _, lv = out[of]
        return float(lv[np.argmin(np.hypot(*(pts - np.array(p, np.float32)).T))])

    def join(name, course, amp, seed, top, w0, w1, bend=.7, mouth=None, bends=0):
        pts = run(course, amp, seed, bends)
        t = np.linspace(0, 1, len(pts))
        out[name] = (pts, w0 + (w1 - w0) * t, mix(top, level_at(pts[-1]) if mouth is None else mouth, t ** bend))
    join("west", WEST_ARM, .6, 9, 6.0, .75, 1.45, bends=2.4)
    join("mill", MILL_RIVER, .08, 11, 7.4, .62, 1.35, .85)
    join("brook", BROOK, .3, 13, 7.0, .45, .75, .8, TARN)
    join("beck", BECK, .45, 15, TARN, .72, 1.0, 1.0)
    join("north", NORTH_STREAM, .3, 17, 5.6, .45, .72, bends=1.0)
    join("thorn", THORN_STREAM, .25, 19, 7.6, .72, 1.15)
    join("hunt", HUNT_STREAM, .15, 21, 6.4, .42, .65, bends=1.0)
    join("calden", CALDEN_WATER, .7, 23, 3.0, 1.3, 2.2, 1.0, .1, bends=1.5)
    for i, (name, (pts, half, level)) in enumerate(out.items()):  # nowhere the same width for long
        q = np.arange(len(pts), dtype=np.float32)
        out[name] = (pts, half * (1 + .5 * fbm(q / 9, q * 0 + 11.5 + i, 3, 41)), level)
    # the mill's pond, held back by the weir, and the white fall under it (Ch 6)
    pts, half, level = out["mill"]
    i = int(np.argmin(np.hypot(*(pts - np.array((310.1, 99.4), np.float32)).T)))
    held = np.hypot(*(pts - pts[i]).T)
    up = np.arange(len(pts)) <= i
    half = half + np.where(up, .75 * smooth(7.5, 1.5, held), 0)
    level = np.where(up, np.maximum(level, level[i] + .55), level)
    out["mill"] = (pts, half, level)
    return out


TARN = 3.6                         # the tarn's level
MARSH_AT, MARSH_R = (341, 51), 17  # the reeds and the ring, on the Wend's west bank


def the_wood(X, Y):
    """Signed distance to the Thornwild's edge, negative under the trees: it comes right down to the Wend (Ch 8), and a
    belt of trees stands on the far bank from the river line, where the grey ones stand by day (Ch 9)."""
    east = points(B._open_curve([(x, y) for x, y in WEND if y < 162 or x > 356]))
    edge = [tuple(p) for p in east] + [(366, 172), (382, 186), (398, 208), (412, 238), (436, 264), (470, 286), (500, 390), (660, 390), (660, -180)]
    d = poly_dist(X, Y, edge)
    far = smooth(164, 180, Y)                                  # ragged only where it runs out into the south
    d = d + far * (16 * fbm(X / 38, Y / 38, 3, 153) + 8 * fbm(X / 12, Y / 12, 4, 151))
    belt = poly_dist(X, Y, [(364, 82), (365, 88), (359.5, 94), (359, 103), (363, 112), (358, 120), (352, 122), (348, 112), (347, 98), (351, 88), (358, 82)])
    return np.minimum(d, belt + 5 * fbm(X / 9, Y / 9, 4, 155))


# ------------------------------------------------------------ the land
def raise_land(X, Y, places):
    """The land before the rain: heights, and the soft masks the colours use."""
    m = {}
    n1 = fbm(X / 70, Y / 70, 5, 3)
    n2 = fbm(X / 22, Y / 22, 5, 11)
    # the coast, far off in the west: no one has stood on it yet
    coast = np.array(COAST, np.float32)
    cx = np.interp(Y[:, 0], coast[:, 1], coast[:, 0])[:, None]
    m["sea"] = d = X - cx + fbm(X / 34, Y / 26, 6, 41, .55) * 20 + fbm(X / 5, Y / 5, 3, 47) * 1.6
    land = smooth(-.2, 1.6, d) * (1.2 + .5 * fbm(X / 12, Y / 12, 3, 8)) + 2.1 * smooth(0, 26, d)
    down = ridged(X / 58 + .3 * n1, Y / 44, 3, 15, .45)       # the low country rolls: long downs with a brook's crease between
    h = land + (2.2 * n1 + 3.3 * (down - .42)) * smooth(6, 46, d) + 1.0 * n2 * smooth(2, 20, d)
    floor = -.3 - 5.5 * (1 - np.exp(np.minimum(d, 0) / 26)) + .35 * n2
    h = np.where(d < 0, np.minimum(h * smooth(-1.5, 0, d) + floor * (1 - smooth(-1.5, 0, d)), .0 - .05), h)

    # Edgemoor's horse hills: high round backs, stone at the top (Tale 1)
    e = np.exp(-(((X - 52) / 31) ** 2 + ((Y - 100) / 27) ** 2) ** 1.4)
    wx, wy = X + 6 * noise(X / 26, Y / 26, 61), Y + 5 * noise(X / 26, Y / 26, 67)
    dome = lambda sx, sy, k: smooth(.0, .95, cells(wx / sx, wy / sy, k))
    bil = .68 * dome(17, 12, 71) + .22 * dome(8, 6, 73) + .22 * (.5 + .5 * n2)
    m["hills"] = e
    h += e * smooth(3, 14, d) * (1.6 + 10.5 * np.clip(bil, 0, 1) ** .8)

    # the moor the drove road goes over, north of the tarn; its shoulder comes down in the east (Ch 5)
    moor = smooth(1.12, .55, np.hypot((X - 201) / 23, (Y - 104) / 16) + .22 * n2)
    m["moor"] = moor
    hag = smooth(-.05, .18, fbm(X / 11 + .6 * n2, Y / 6.5, 5, 83, .6))
    h += moor * (3.0 + 1.6 * n2 + .5 * hag)
    m["hag"] = hag
    # the turnip slope: the land goes down east in long brown steps
    turn = smooth(1.1, .6, np.hypot((X - 211) / 9.5, (Y - 95) / 7.5))
    m["turnip"] = turn
    lie = np.clip((219 - X) / 13, 0, 1)
    tread = np.floor(lie * 4 + .15 * n2) / 4 + smooth(.62, 1, (lie * 4 + .15 * n2) % 1) / 4
    h = mix(h, 5.4 + 3.4 * tread, turn * .8)

    # the hill country north-east of the tarn: long folds going down toward Coldmere, the inn at the top of them (Ch 6)
    hc = smooth(1.15, .5, np.hypot((X - 275) / 55, (Y - 84) / 32) + .16 * n2)
    m["hillc"] = hc
    a = .62                                                    # the way the folds run: south-west
    u, v = X * np.cos(a) - Y * np.sin(a), X * np.sin(a) + Y * np.cos(a)
    fold = .5 + .5 * np.sin((u + 7 * noise(X / 30, Y / 30, 87)) * 2 * np.pi / 15.5)
    fold = .62 * fold ** 1.3 + .38 * dome(9.5, 7, 79)
    h += hc * (1.4 + 7.0 * fold * (.75 + .5 * smooth(70, 0, np.hypot(X - 262, (Y - 72) * 1.2))))

    # the Greywater: crests drawn, the rest let fall from them; ridged noise breaks the flanks
    wob = fbm(X / 40, Y / 40, 4, 101)
    wx, wy = X + 9 * wob + 3 * noise(X / 11, Y / 11, 103), Y + 9 * fbm(X / 40, Y / 40, 4, 107) + 3 * noise(X / 11, Y / 11, 109)
    r1, r2 = ridged(wx / 36, wy / 36, 6, 113, .5), ridged(wx / 13, wy / 13, 4, 131, .5)
    top = np.zeros(h.shape, np.float32)
    for line in CRESTS:
        line = np.array(line, np.float32)
        q, s = along(X + .55 * (wx - X), Y + .55 * (wy - Y), line[:, :2], 95)
        ln = np.hypot(*np.diff(line[:, :2], axis=0).T)
        hh = np.interp(s, np.concatenate([[0], np.cumsum(ln)]) / ln.sum(), line[:, 2])
        reach = 7 + .62 * hh
        k = np.clip(1 - q * (1.18 - .62 * r1) / reach, 0, 1)
        top = np.maximum(top, np.where(q < 1e5, hh * (k ** 1.75 * .92 + .08 * k), 0))
    top = blur(top, PX * .4)
    M = smooth(1.0, 13, top)
    rough = M * (np.clip(top, 0, 40) * .34 * (r1 - .42) + np.clip(top, 0, 26) * .24 * (r2 - .42))
    h = h + top + rough
    foot = smooth(0, 1.4, top) * (1 - M)
    h += foot * 1.6 * (.6 + r2)
    m["mount"] = np.maximum(M, 0)
    # the shoulder the House stands on (Ch 1): a prow of rock, a shelf under its gate where the springs steam, then the cliff
    sx = 168 + (Y - 66) * .10
    prow = np.exp(-(np.abs(X - sx) / (9.5 + 1.6 * n2)) ** 3.2)
    face = np.interp(Y[:, 0], [42, 52, 57, 62, 74.5, 76, 80.2, 81.5, 90, 99.5, 103, 114, 124], [44, 33, 28.6, 28, 28, 25.6, 25.2, 22.6, 14, 6.6, 5.2, 4.3, 3.8])[:, None]
    h = mix(h, face + (.9 * n2 + 1.5 * (r2 - .42)) * smooth(79, 83, Y) * smooth(106, 97, Y), prow * smooth(44, 56, Y) * smooth(124, 108, Y))
    for gx, w in ((153, 6.0), (185, 6.0)):                     # a gully down either side of it, so it stands clear
        g = np.exp(-((X - gx - (Y - 72) * (.12 if gx > 160 else -.08)) / w) ** 2) * smooth(54, 68, Y) * smooth(114, 94, Y)
        h -= g * np.clip(h - 5.5, 0, 9) * .8
    m["mount"] = np.maximum(m["mount"], prow * smooth(52, 58, Y) * smooth(105, 99, Y))

    # the Thornwild's ground: it climbs from the river, a ridge along its north (Ch 8), high valleys past that
    wood = m["wood"] = the_wood(X, Y)
    deep = smooth(-2, -34, wood) * (X > 354)
    ridge = np.exp(-((Y - np.interp(X, [370, 400, 430, 470], [25, 35, 42, 40]) + 4 * noise(X / 30, X * 0 + .7, 163)) / 7) ** 2) * smooth(368, 384, X) * smooth(506, 466, X)
    h += deep * (3.4 + 3.6 * n1 + 1.8 * n2) + ridge * (6.5 + 4 * r1)
    hold = np.exp(-((X - 396) / 18) ** 2 - ((Y - 93) / 20) ** 2)
    h += hold * smooth(0, -12, wood) * 3.2

    # Calden's white rock (Tale 3)
    k = np.hypot((X - 180) / 9.6, (Y - 257) / 8.3) + .16 * noise(X / 7, Y / 7, 193) + .07 * noise(X / 2.6, Y / 2.6, 191)
    m["rock"] = smooth(1.20, 1.02, k)
    h = mix(h, 7.6 + .5 * n2, smooth(1.22, .98, k) ** .8)

    # the fields: the low country between all that
    f = smooth(5, 16, d) * (1 - smooth(.10, .4, e)) * (1 - smooth(.05, .5, moor)) * (1 - smooth(.15, .55, hc)) * smooth(2.5, .3, top) * smooth(1.5, 7, wood) * (1 - m["rock"])
    f *= smooth(1.1, 1.4, np.hypot((X - MARSH_AT[0]) / MARSH_R, (Y - MARSH_AT[1]) / (MARSH_R * .8)))
    f *= smooth(-.30, -.10, n1 + .6 * n2) * smooth(-10, 46, Y + 20 * n1)                       # not all of it is under the plough
    m["field"] = f
    h = mix(h, blur(h, 3 * PX) * .85 + 3.2 * .15, f * .7)
    return h.astype(np.float32), m


def rain(h, keep, drops, seed=7, steps=56):
    """Droplet erosion: rain falls everywhere at once, runs downhill, cuts where it is fast and lays down where it slows.
    keep (0 to 1): how much of the cut each cell takes."""
    rng = np.random.default_rng(seed)
    hh, ww = h.shape
    h = h.copy()
    flow = np.zeros(h.size, np.float32)
    batch = 40000
    for _ in range(max(1, drops // batch)):
        x, y = rng.uniform(1, ww - 3, batch).astype(np.float32), rng.uniform(1, hh - 3, batch).astype(np.float32)
        dx = dy = np.zeros(batch, np.float32)
        v, water, silt = np.full(batch, 1.0, np.float32), np.ones(batch, np.float32), np.zeros(batch, np.float32)
        dh = np.zeros(h.size, np.float64)
        flat = h.ravel()
        for _s in range(steps):
            ix, iy = x.astype(np.int64), y.astype(np.int64)
            fx, fy = x - ix, y - iy
            i = iy * ww + ix
            a, b, c, d = flat[i], flat[i + 1], flat[i + ww], flat[i + ww + 1]
            gx, gy = (b - a) * (1 - fy) + (d - c) * fy, (c - a) * (1 - fx) + (d - b) * fx
            z = a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy
            dx, dy = dx * .12 - gx * .88, dy * .12 - gy * .88
            ln = np.hypot(dx, dy) + 1e-7
            dx, dy = dx / ln, dy / ln
            nx, ny = np.clip(x + dx, 1, ww - 3), np.clip(y + dy, 1, hh - 3)
            jx, jy = nx.astype(np.int64), ny.astype(np.int64)
            ux, uy = nx - jx, ny - jy
            j = jy * ww + jx
            z2 = flat[j] * (1 - ux) * (1 - uy) + flat[j + 1] * ux * (1 - uy) + flat[j + ww] * (1 - ux) * uy + flat[j + ww + 1] * ux * uy
            drop = z2 - z
            cap = np.maximum(-drop, .004) * v * water * 7.5
            lay = np.where(drop > 0, np.minimum(drop, silt), np.where(silt > cap, (silt - cap) * .28, 0))
            cut = np.where((drop <= 0) & (silt <= cap), np.minimum((cap - silt) * .32, -drop), 0)
            ch = lay - cut
            silt = silt - ch
            for k, wgt in ((i, (1 - fx) * (1 - fy)), (i + 1, fx * (1 - fy)), (i + ww, (1 - fx) * fy), (i + ww + 1, fx * fy)):
                dh += np.bincount(k, ch * wgt, h.size)
            flow += np.bincount(i, water, h.size).astype(np.float32)
            v = np.sqrt(np.maximum(v * v - drop * 3.2, .02))
            water = water * .975
            x, y = nx, ny
        dh = np.clip(dh.reshape(h.shape), -.16, .07).astype(np.float32)  # many drops in one cell never dig a pit or raise a spike
        h += (dh * .5 + blur(dh, 1) * .5) * keep
    return h, flow.reshape(h.shape)


def slump(h, talus, rounds):
    """Loose ground slides until no slope is steeper than it can hold."""
    for _ in range(rounds):
        for ax, st in ((0, 1), (1, 1), (0, -1), (1, -1)):
            d = h - np.roll(h, st, ax)
            t = np.clip(d - talus, 0, None) * .22
            h = h - t + np.roll(t, -st, ax)
    return h


def cut_water(h, X, Y, riv, m):
    """The rivers' beds and banks, the tarn, the marsh."""
    wet, dry, beds = np.zeros(h.shape, np.float32), h, np.full(h.shape, 1e3, np.float32)
    for name, (pts, half, level) in riv.items():
        big = name in ("wend", "calden")
        d, s = along(X, Y, pts, 24 if big else 12)
        t = np.linspace(0, 1, len(pts))
        hw, lv = np.interp(s, t, half), np.interp(s, t, level)
        out = d - hw + (.42 if big else .16) * fbm(X / 2.6, Y / 2.6, 3, 233)  # a bank is bitten and silted, never a line
        reach = 18 if big else 9
        bed = lv - (.85 if big else .40) * np.sqrt(np.clip(1 - (d / hw) ** 2, 0, 1)) - .06
        bank = lv + .16 + np.maximum(out, 0) * (.16 if big else .20) + (np.maximum(out, 0) / (6 if big else 4.2)) ** 2
        low = lv + .16 + np.maximum(out, 0) * .02
        beds = np.where(out < 0, np.minimum(beds, bed), beds)
        near = smooth(reach, 0, out)
        g = np.where(out < 0, bed, mix(h, np.clip(h, low, np.maximum(bank, low)), near))
        h = np.where(d < 1e5, mix(h, g, smooth(reach, reach * .8, out)), h)
        soft = smooth(.6, 3, out) * smooth(reach, reach * .5, out)
        h = mix(h, blur(h, 1.3 * PX), soft)
        wet = np.maximum(wet, smooth(5 if big else 2.4, 0, out))
    h = np.minimum(h, beds)                                    # where two meet, neither lays its bank across the other
    t = poly_dist(X, Y, TARN_SHORE) + .9 * fbm(X / 5, Y / 5, 3, 201)
    h = np.where(t < 0, np.minimum(TARN - .1 - 1.7 * smooth(0, -7, t), h), mix(h, np.clip(h, TARN + .14 + t * .04, TARN + .2 + t * .2), smooth(9, 0, t)))
    for name in ("beck", "brook"):                             # where they leave the tarn and reach it, its rim is their bed
        pts, half, level = riv[name]
        d, s = along(X, Y, pts, 6)
        tt = np.linspace(0, 1, len(pts))
        hw, lv = np.interp(s, tt, half), np.interp(s, tt, level)
        h = np.where(d < hw, np.minimum(h, lv - .3 * np.sqrt(np.clip(1 - (d / hw) ** 2, 0, 1)) - .05), h)
    wet = np.maximum(wet, smooth(4, 0, t))
    h = mix(dry, h, smooth(-.5, 2.5, m["sea"]))                # the shore is the sea's
    k = np.hypot((X - MARSH_AT[0]) / MARSH_R, (Y - MARSH_AT[1]) / (MARSH_R * .74)) + .22 * fbm(X / 9, Y / 9, 4, 211)
    dw, sw = along(X, Y, riv["wend"][0], 40)
    fen = smooth(1.12, .74, k) * (m["wood"] > 2.2)             # the west bank only: the trees have the other
    level = m["marsh"]
    pools = level + .34 * fbm(X / 3.4, Y / 2.6, 4, 223) + .02 + .3 * smooth(.45, 1.1, k)
    ring = smooth(4.6, 3.4, np.hypot(X - 345, (Y - 49) * 1.1))  # open ice where the stones stand (Ch 7)
    pools = mix(pools, level - .25, ring)
    h = mix(h, pools, fen * smooth(2.2, 4.0, dw))
    m["fen"], m["wet"] = fen * (1 - ring), np.maximum(wet, fen * .8)
    return h


def seat(h, X, Y, m, places, sights):
    """Level ground under whatever stands on it, the causeway over the marsh, and the flat before the river line."""
    rad = {"village": 6.2, "mill": 3, "landing": 3, "holdfast": 4.6, "hamlet": 3, "town": 4.6, "fold": 1.6, "inn": 1.6, "watermill": 1.6, "stone": 1.2}
    spots = [(p["x"], p["y"], rad.get(p["kind"], 0) * (.75 if p.get("small") else 1)) for p in places + sights] + [(x, y, 3.6) for x, y in VILLAGES] + [(x, y, 1.6) for x, y in FARMS]
    spots.append((176, 104, 2.4))                              # the winch-house
    for x, y, r in spots:
        if not r:
            continue
        i, j, k = int((y - Y0) * PX), int((x - X0) * PX), int(r * 2 * PX)
        w = (slice(max(0, i - k), i + k), slice(max(0, j - k), j + k))
        d = np.hypot(X[w] - x, (Y[w] - y) * 1.1)
        lv = float(np.median(h[w][d < r * .6]))
        h[w] = mix(h[w], np.where(h[w] < .1, h[w], mix(lv, h[w], .12)), smooth(r * 1.7, r * .75, d) * (1 - .85 * m["wet"][w]) * (h[w] > .3))
    # the valley's throat, four hundred paces from the river, and the flat between (Ch 10)
    d, s = along(X, Y, np.array(VALLEY, np.float32), 9)
    for x, y in ((375.2, 91.8), (375.2, 103.6), (375, 81.5)):  # its two shoulders, and the shoulder of rock at the north bend
        k = np.hypot((X - x) / 3.6, (Y - y) / 2.8)
        h = h + 4.0 * smooth(1.2, 0, k) * (1 - m["wet"])
    lv = np.interp(s, [0, .5, 1], [float(h[int((93 - Y0) * PX), int((387 - X0) * PX)]), 4.9, 3.5])
    wide = np.interp(s, [0, .28, .52, .62, 1], [1.4, 1.2, 1.8, 3.4, 5.0])
    h = mix(h, lv, smooth(wide + 2.2, wide, d) * .92 * (1 - m["wet"]))
    d, _ = along(X, Y, np.array(NORTH_ROAD[-3:], np.float32), 4)  # the causeway of old stones, barely wider than a cart (Ch 7)
    h = np.where(d < .55, np.maximum(h, m["marsh"] + .42), h)
    return h


# ------------------------------------------------------------ the colours
def C(*rgb):
    return np.array(rgb, np.float32) / 255


def lay(col, tone, a):
    return col + (tone - col) * a[..., None]


def fields(X, Y, m):
    """The low country's patchwork: strips and closes between hedges, each with its crop and the lie of its furrows.
    Returns (colour, the hedge's nearness, furrow shade)."""
    a = .34 + .05 * noise(X / 120, Y / 120, 301)  # the grain of the land turns slowly
    wx, wy = X + 2.2 * noise(X / 17, Y / 17, 303), Y + 2.2 * noise(X / 17, Y / 17, 307)
    u, v = wx * np.cos(a) + wy * np.sin(a), -wx * np.sin(a) + wy * np.cos(a)
    cu, cv = 12.0, 7.6
    d1 = np.full(X.shape, 1e6, np.float32)
    d2, who = d1.copy(), np.zeros(X.shape, np.int64)
    gu, gv = np.floor(u / cu), np.floor(v / cv)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            ku, kv = gu + i, gv + j
            hsh = _hash(ku, kv, 311).astype(np.int64)
            pu, pv = (ku + .5 + ((hsh & 255) / 255 - .5) * .62) * cu, (kv + .5 + ((hsh >> 8 & 255) / 255 - .5) * .62) * cv
            q = np.maximum(np.abs(u - pu) * .92, np.abs(v - pv) * 1.18) + .18 * np.hypot(u - pu, v - pv)
            n1 = q < d1
            d2 = np.where(n1, d1, np.minimum(d2, q))
            who, d1 = np.where(n1, hsh, who), np.where(n1, q, d1)
    edge = d2 - d1
    crops = np.array([C(158, 138, 84), C(108, 114, 64), C(118, 98, 70), C(128, 130, 78), C(94, 106, 60), C(170, 150, 96), C(104, 90, 66), C(112, 122, 68),
                      C(122, 124, 72), C(100, 110, 62), C(136, 124, 80)])
    pick = (who >> 16) % len(crops)
    col = crops[pick] * (.9 + .2 * ((who >> 20 & 15) / 15))[..., None]
    lie = np.where((who >> 24) & 1, u, v)
    furrow = .5 + .5 * np.sin(lie * 2 * np.pi / 2.1)
    furrow = np.where((who >> 25) % 3 == 0, .5, furrow)
    return col, edge, furrow


WAYS = [  # course, half width, tone, how worn (map.js keeps the snow off them by it)
    (HOLLOWAY, .56, (150, 122, 84), .95), (CALDEN_ROAD, .55, (156, 132, 96), .8), (RIVER_ROAD, .42, (150, 128, 94), .75), (FAR_BANK, .38, (146, 124, 92), .7), (LINK, .34, (146, 122, 88), .6), (DROVE, .42, (142, 116, 82), .8),
    (SHORE, .36, (146, 122, 88), .7), (TRACKS, .42, (142, 118, 84), .75), (NORTH_ROAD, .40, (146, 126, 96), .7), (WALKERS, .62, (120, 104, 84), .9),
    (HILL_ROAD, .36, (156, 134, 98), .7), (RIVER_WAY, .45, (156, 134, 98), .7), (MILL_WAY, .38, (146, 122, 88), .7), (VALLEY, .5, (120, 104, 80), .85),
] + [(b, .26, (120, 104, 84), .55) for b in BRAID]


def paint(h, X, Y, m, flow, riv, places, sights):
    gx, gy = np.gradient(h, 1 / PX, axis=1), np.gradient(h, 1 / PX, axis=0)
    slope = np.hypot(gx, gy)
    n1, n2, n3 = fbm(X / 34, Y / 34, 5, 401), fbm(X / 9, Y / 9, 5, 409), fbm(X / 2.6, Y / 2.6, 4, 419)
    d = m["sea"]
    grass = mix(C(88, 98, 56), C(122, 118, 74), smooth(-.5, .5, n1 + .4 * n2)[..., None])
    col = grass * (1 + .12 * n3)[..., None]
    col = lay(col, C(128, 112, 72), smooth(.05, .5, n2 - .3 * n1) * .5)
    col = lay(col, C(72, 86, 48), smooth(.1, .5, -n2 - .2 * n1) * .5)
    col = lay(col, C(128, 122, 80), smooth(.12, .6, m["hills"]) * (.55 + .45 * n2))  # Edgemoor's gold, stone at the top of it
    col = lay(col, C(98, 110, 58), smooth(.1, .6, m["hills"]) * smooth(.35, .05, slope) * .5)
    col = lay(col, C(134, 130, 122), smooth(.2, .6, m["hills"]) * smooth(9.5, 13, h + 1.6 * n2) * .7)
    col = lay(col, mix(C(108, 108, 72), C(94, 88, 64), smooth(-.2, .3, n2)[..., None]), smooth(.1, .6, m["hillc"]) * .8)  # sheep country
    col = lay(col, C(118, 112, 104), smooth(.2, .6, m["hillc"]) * smooth(.75, 1.2, slope + .3 * n3) * .7)
    # the moor: peat, bracken, heather
    heath = mix(C(96, 78, 54), C(110, 82, 78), smooth(-.1, .45, n2)[..., None])
    heath = heath * (.92 + .28 * n3)[..., None]
    heath = lay(heath, C(62, 52, 40), (1 - m["hag"]) * .6 + smooth(-.05, -.4, n2 + .5 * n3) * .3)
    heath = lay(heath, C(128, 112, 66), smooth(.15, .5, n1) * .6)
    col = lay(col, heath, m["moor"])
    # fields
    fcol, edge, furrow = fields(X, Y, m)
    fcol = fcol * (.93 + .12 * furrow)[..., None] * (1 + .09 * n3 + .07 * n2)[..., None]
    fcol = lay(fcol, C(78, 88, 50), smooth(.8, .25, edge) * .6)
    col = lay(col, fcol, smooth(.35, .75, m["field"]) * smooth(.75, .4, slope))
    rows = .5 + .5 * np.sin((X * .5 + Y) * 2 * np.pi / 1.9)
    col = lay(col, mix(C(86, 62, 42), C(108, 84, 56), rows[..., None]) * (1 + .15 * n3)[..., None], smooth(.3, .6, m["turnip"]))  # leaves gone to rags (Ch 5)
    # rock, where it is steep or high; strata lie across the faces
    M = m["mount"]
    strata = np.sin((h + 1.6 * n2) * 2.6) * .5 + .5
    rock = mix(C(84, 80, 82), C(128, 121, 113), (strata * .55 + .45 * smooth(-.4, .4, n3))[..., None])
    rock = lay(rock, C(82, 74, 66), smooth(.1, .5, n1) * .5)
    alp = lay(col, C(104, 106, 66), smooth(.05, .3, M))
    alp = lay(alp, C(120, 112, 88), smooth(10, 20, h) * .7)
    bare = np.maximum(smooth(.62, 1.25, slope + .25 * n3), smooth(17, 25, h + 4 * n2)) * smooth(.02, .16, M + .1 * (h > 7) * (m["hills"] < .1))
    col = lay(alp, rock, bare)
    f = np.log1p(flow) / np.log1p(np.percentile(flow, 99.7))
    m["flow"] = np.clip(f, 0, 1)
    col = lay(col, C(148, 138, 122), smooth(.5, .95, f) * smooth(.1, .4, M) * .55)  # what the rain washed out
    col = lay(col, C(150, 142, 118), smooth(1.4, 0, np.hypot(X - 162, (Y - 78.4) * 1.6) - 2.6 + n2) * .6)  # the springs' ground, under the gate
    col = lay(col, mix(C(214, 208, 194), C(168, 160, 148), (strata * smooth(.5, 1.2, slope))[..., None]), m["rock"])  # Calden's white rock
    # the wood's floor
    col = lay(col, C(46, 50, 34) * (1 + .3 * n3)[..., None], smooth(3, -2, m["wood"]) * (1 - .8 * bare))
    # marsh, banks and shore
    reed = mix(C(104, 100, 62), C(156, 142, 98), smooth(-.2, .4, n3)[..., None])
    col = lay(col, reed, m["fen"])
    col = lay(col, C(78, 92, 48), m["wet"] * (1 - m["fen"]) * .55)
    shore = smooth(4.2, .6, d + 1.4 * n3) * smooth(2.4, .7, h)
    col = lay(col, C(170, 152, 118), shore)
    col = lay(col, C(118, 110, 104) * (.8 + .4 * strata)[..., None], smooth(6, 1, d) * smooth(.5, 1.0, slope))
    sea = lay(np.broadcast_to(C(118, 122, 104), col.shape).copy(), C(34, 50, 62), smooth(-.2, -3.4, h))
    col = np.where((d < .4)[..., None] & (h < .05)[..., None], sea, col)
    for pts, half, level in riv.values():  # the beds
        dd, s = along(X, Y, pts, 8)
        hw = np.interp(s, np.linspace(0, 1, len(pts)), half)
        col = lay(col, C(92, 86, 68) * (1 + .2 * n3)[..., None], smooth(.5, -.1, dd - hw))
    col = lay(col, C(150, 140, 122) * (1 + .25 * n3)[..., None], smooth(2.6, .8, np.hypot(X - 359, (Y - 161) * .8)) * smooth(0, .4, h - 1.6) * .8)  # the ford's gravel shore
    col = lay(col, C(48, 46, 42), smooth(1.5, -1, poly_dist(X, Y, TARN_SHORE)))
    # the ways
    way = np.zeros(h.shape, np.float32)
    for course, w, tone, a in WAYS:
        dd, _ = along(X + .4 * n2, Y + .4 * n2, points(B._open_curve(course)), 4)
        k = smooth(w + .30, w - .15, dd) * a
        col = lay(col, C(*tone) * (1 + .12 * n3)[..., None], k)
        col = lay(col, C(60, 54, 40), smooth(w + .9, w + .3, dd) * (1 - k) * .35)
        way = np.maximum(way, smooth(w + 1.3, w + .3, dd))
    dd, _ = along(X, Y, np.array(STEPS, np.float32), 4)
    m["steps"] = smooth(.75, .35, dd)
    col = lay(col, C(204, 198, 188), m["steps"] * .92)
    way = np.maximum(way, smooth(1.4, .6, dd))
    dd, _ = along(X, Y, points(B._open_curve(THORN_STREAM)), 4)
    way = np.maximum(way, smooth(1.5, .8, dd))
    m["way"], m["edge"] = way, edge
    trod = [(p["x"], p["y"], {"city": 7, "village": 5, "house": 3, "mill": 3, "landing": 2.4}.get(p["kind"], 0)) for p in places if p.get("draw") is not False or p["id"] == "winch-house"]
    trod += [(p["x"], p["y"], {"holdfast": 3.4, "hamlet": 2.4, "town": 3.6, "inn": 1.4, "watermill": 1.4, "stone": 1.0, "fold": 1.2}.get(p["kind"], 0)) for p in sights] + [(x, y, 2.4) for x, y in VILLAGES]
    for x, y, r in trod:  # trodden ground round the houses
        if r:
            col = lay(col, C(134, 118, 90), smooth(r, r * .5, np.hypot(X - x, Y - y) + 1.0 * n2) * .7)
    for x, y, r in ((403, 91, 2.5), (371.6, 91.4, 1.4)):  # the burned clearing (Ch 8) and the burn-ground in the river's bend (Ch 9)
        col = lay(col, C(20, 18, 18), smooth(r, r * .55, np.hypot(X - x, Y - y) + .4 * n3) * .95)
    for p in sights:  # the turnip field: a long brown slope, in rows (Ch 5)
        if p["kind"] == "field":
            u, v = (X - p["x"]) * .94 + (Y - p["y"]) * .34, (Y - p["y"]) * .94 - (X - p["x"]) * .34
            k = smooth(1.05, .82, np.maximum(np.abs(u) / 5.6, np.abs(v) / 3.3) + .10 * n3)
            col = lay(col, mix(C(58, 42, 29), C(92, 70, 46), (.5 + .5 * np.sin(v * 2 * np.pi / .62))[..., None]), k * .94)
    # the shade that lies in hollows whatever the sun does
    ao = np.ones(h.shape, np.float32)
    for r, k in ((2, .55), (7, .10), (20, .035)):
        ao -= np.clip((blur(h, r * PX / 2) - h) * k, -.12, .34)
    col = col * np.clip(ao, .45, 1.12)[..., None]
    return np.clip(col, 0, 1), slope


# ------------------------------------------------------------ the trees
def plant(h, X, Y, m, slope, riv, places, sights):
    """Everything that stands in its thousands: (x, y, kind, size, turn). Kinds: 0 a pine, 1 a broad tree, 2 a bush of a hedge,
    3 a bare tree, 4 a length of dry-stone wall, 5 reeds. None in the water, on a road or in a village."""
    rng = np.random.default_rng(19)
    dry = np.ones(h.shape, np.float32) * smooth(.5, 2.5, m["sea"]) * (m["way"] < .1)
    for name, (pts, half, _) in riv.items():
        dd, s = along(X, Y, pts, 8)
        dry *= dd > np.interp(s, np.linspace(0, 1, len(pts)), half) + (.9 if name == "wend" else .45)
    dry *= poly_dist(X, Y, TARN_SHORE) > 1.2
    clear = [(p["x"], p["y"], {"city": 9.5, "village": 6.4, "house": 5.5 if p["id"] == "saint-ysoldes" else 3, "mill": 4, "landing": 4, "ford": 2.4, "marsh": 3}.get(p["kind"], 0)) for p in places]
    clear += [(p["x"], p["y"], {"holdfast": 5.4, "hamlet": 3.6, "town": 5, "fold": 2, "inn": 2.4, "watermill": 2.2, "stone": 2.6, "burned": 4.6, "ring": 5, "lamp": 3.4, "lampline": 4.4, "bridge": 2.2, "weir": 2.6, "gibbet": 2.4, "slab": 2.2, "field": 5, "bend": 2.4, "elbow": 2, "meadow": 3}.get(p["kind"], 0) * (.7 if p.get("small") else 1)) for p in sights]
    clear += [(x, y, 4) for x, y in VILLAGES] + [(x, y, 2) for x, y in FARMS] + [(371.6, 91.4, 2.4), (195, 146, 3)]  # the burn-ground, Coldmere's fair-ground
    for x, y, r in clear:
        if r:
            dry *= np.hypot(X - x, Y - y) > r
    dd, _ = along(X, Y, np.array(VALLEY, np.float32), 9)
    dry *= (dd > np.where(X < 373, 5.0, 1.5))                   # the flat before the river line
    line = along(X, Y, np.array([(x, y) for x, y in WEND if 68 < y < 124], np.float32), 8)[0]
    dry *= ~((line < 4.2) & (X > 362) & (m["wood"] < 0) & (Y > 76) & (Y < 116))  # and the walk behind the stakes
    grove = fbm(X / 11, Y / 11, 4, 503)
    out = []

    def at(a, x, y):
        return a[np.clip(((y - Y0) * PX).astype(int), 0, H - 1), np.clip(((x - X0) * PX).astype(int), 0, W - 1)]

    def add(x, y, kind, size, turn=None):
        out.append(np.stack([x, y, np.full(len(x), kind), np.broadcast_to(size, x.shape), rng.uniform(0, 2 * np.pi, len(x)) if turn is None else turn % (2 * np.pi)], 1))

    def sow(chance, gap, kind, size, spread=.35, wet=False):
        """A jittered lattice, gap apart; each point grows with the chance its cell gives it."""
        gx, gy = np.meshgrid(np.arange(X0 + 1, X1 - 1, gap), np.arange(Y0 + 1, Y1 - 1, gap * .87))
        gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * gap / 2
        gx, gy = gx + rng.uniform(-.42, .42, gx.shape) * gap, gy + rng.uniform(-.42, .42, gx.shape) * gap
        ok = rng.uniform(0, 1, gx.shape) < at(chance if wet else chance * dry, gx, gy)
        add(gx[ok], gy[ok], kind, (size * (1 + rng.uniform(-spread, spread, gx.shape)))[ok])

    # along the seams of the fields: hedges in the low country, dry-stone walls in the hills
    ex, ey = np.gradient(blur(m["edge"], 1), 1 / PX, axis=1), np.gradient(blur(m["edge"], 1), 1 / PX, axis=0)

    def seam(where, gap, kind, size, keep):
        fine = min(gap, 1.4) * .5
        gx, gy = np.meshgrid(np.arange(X0 + 2, X1 - 2, fine), np.arange(Y0 + 2, Y1 - 2, fine))
        gx, gy = gx.ravel() + rng.uniform(-.2, .2, gx.size), gy.ravel() + rng.uniform(-.2, .2, gx.size)
        ok = (at(m["edge"], gx, gy) < 1.0) & (at(where, gx, gy) > .5)
        gx, gy = gx[ok], gy[ok]
        for _ in range(3):                                     # each point slides down to the seam itself
            e, a, b = at(m["edge"], gx, gy), at(ex, gx, gy), at(ey, gx, gy)
            q = np.maximum(a * a + b * b, .2)
            gx, gy = gx - e * a / q * .8, gy - e * b / q * .8
        seen, ok = set(), np.zeros(len(gx), bool)
        for i, c in enumerate(zip((gx / gap).astype(int), (gy / gap).astype(int))):
            if c not in seen:
                seen.add(c)
                ok[i] = True
        ok &= (rng.uniform(0, 1, len(gx)) < keep) & (at(dry, gx, gy) > 0) & (at(m["edge"], gx, gy) < .5) & (fbm(gx / 9, gy / 9, 2, 521) > -.22) & (at(slope, gx, gy) < 1.1)
        gx, gy = gx[ok], gy[ok]
        ci, cj = ((gx - X0) / gap).astype(int), ((gy - Y0) / gap).astype(int)
        crowd = np.zeros((cj.max() + 6, ci.max() + 6), np.int32)
        np.add.at(crowd, (cj + 2, ci + 2), 1)
        near = sum(crowd[cj + 2 + a, ci + 2 + b] for a in range(-2, 3) for b in range(-2, 3))
        gx, gy = gx[near < 12], gy[near < 12]                  # where seams run together there is a gap, not a heap
        turn = np.arctan2(-at(ex, gx, gy), -at(ey, gx, gy))      # square to the slope toward the seam
        add(gx, gy, kind, size * rng.uniform(.85, 1.15, len(gx)), turn)

    def beside(course, off, gap, kind, size, a=0.0, b=1.0):
        """A wall or a hedge down both sides of a road."""
        p = points(B._open_curve(course), 16)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        q = np.arange(a * s[-1], b * s[-1], gap)
        x, y = np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])
        tx, ty = np.gradient(x), np.gradient(y)
        ln = np.hypot(tx, ty) + 1e-6
        live = kind == 2                                       # a hedge grows as it likes; a wall was built
        for side in (-1, 1):
            o = off * side * (1 + (rng.uniform(-.08, .12, len(x)) if live else 0))
            wx, wy = x - ty / ln * o, y + tx / ln * o
            ok = (rng.uniform(0, 1, len(x)) < .82) & (fbm(x / 7, y / 7 + 9 * side, 2, 523) > -.3) if live else np.ones(len(wx), bool)
            for c, w, _, _ in WAYS:                            # never across another road, nor in a yard
                if c is not course:
                    ok &= along(wx[None], wy[None], points(B._open_curve(c)))[0][0] > w + .55
            for cx, cy, r in clear:
                ok &= np.hypot(wx - cx, wy - cy) > min(r, 3.2)
            ok &= at(h, wx, wy) > .4
            add(wx[ok], wy[ok], kind, size * rng.uniform(.75, 1.3, int(ok.sum())) if live else size, np.arctan2(-ty, tx)[ok])

    wood = smooth(.8, -.6, m["wood"]) * smooth(512, 480, X) * smooth(26, 14, h) * smooth(1.5, 1.0, slope)
    glade = smooth(-.66, -.54, fbm(X / 17, Y / 17, 3, 509)) * smooth(.5, .2, m["mount"])
    sow(wood * np.maximum(glade, m["wood"] > -5) * .93, 1.95, 0, 1.24)
    sow(wood * glade * smooth(-.1, .3, grove) * .30, 3.0, 3, 1.25)
    sow(smooth(9, 2, m["wood"]) * smooth(0, 1.2, m["wood"]) * smooth(166, 178, Y) * .35, 2.6, 1, .8)
    low = (1 - m["mount"]) * smooth(1.1, .5, slope) * (1 - m["rock"]) * (m["wood"] > 1)
    sow(low * m["field"] * smooth(.34, .46, grove) * .95, 1.9, 1, .92)            # copses in the fields
    sow(low * (1 - m["moor"]) * (1 - m["field"]) * (1 - m["hills"]) * (1 - m["fen"]) * smooth(.22, .38, grove) * .6, 2.1, 1, .85)
    walled = np.maximum(smooth(.25, .4, m["hills"]), smooth(.3, .5, m["hillc"]) * (Y > 58)) * (1 - m["fen"])
    seam(m["field"] * (walled < .3) * (1 - m["rock"]), .74, 2, .40, .94)
    seam(m["field"] * (walled < .3), 6.0, 1, .8, .5)
    seam(walled * (1 - m["mount"]), .74, 4, 1.0, .98)
    beside(DROVE, .95, .86, 4, 1.0)                              # the drove road between its two walls (Ch 5)
    beside(TRACKS, 1.0, .70, 2, .38, .03, .30)                   # the mill tracks: hedges higher than a cart, then stone walls (Ch 6)
    beside(TRACKS, .95, .86, 4, 1.0, .32, .62)
    beside(HOLLOWAY, 1.12, .62, 2, .40, .03, .96)                # the Holloway between its hedge-banks
    foot = smooth(.03, .14, m["mount"]) * smooth(13.5, 8, h + 3 * grove) * smooth(1.25, .75, slope) * (m["wood"] > 1)
    sow(foot * smooth(-.18, .1, grove) * .85, 1.75, 0, .82)
    sow(smooth(.3, .6, m["hills"]) * smooth(.34, .44, grove) * .4, 1.9, 1, .7)
    sow(m["moor"] * smooth(.4, .5, grove) * .3, 2.4, 0, .6)
    ald = np.exp(-((X - 276) ** 2 + (Y - 69) ** 2) / 14) + np.exp(-((X - 198) ** 2 + (Y - 273) ** 2) / 8)
    sow(ald * .8 * (dry > 0), 1.5, 3, .9)                        # the bare alders by the frozen meadow (Ch 6), the willows below Calden (Tale 3)
    fen = m["fen"] * smooth(-.3, .1, fbm(X / 5, Y / 5, 3, 531)) * (m["way"] < .4) * (h > m["marsh"] - .15)
    sow(fen * .9, 1.0, 5, .85, wet=True)
    return np.concatenate(out)


# ------------------------------------------------------------ writing it down
def pack(h, trees, w, hh):
    lo, hi = float(h.min()), float(h.max())
    q = np.round((h - lo) / (hi - lo) * 65535).astype(np.int64)
    d = np.diff(np.concatenate([np.zeros((hh, 1), np.int64), q], 1), axis=1)
    d = (((d + 32768) & 65535) - 32768)                       # differences, wrapped
    d = ((d << 1) ^ (d >> 63)) & 65535                        # small ones of either sign become small numbers
    t = np.asarray(trees, np.float64)
    t = t[np.lexsort((t[:, 0], (t[:, 1] // 8)))]
    tx = np.round((t[:, 0] - X0) / (X1 - X0) * 65535).astype(np.uint16)
    ty = np.round((t[:, 1] - Y0) / (Y1 - Y0) * 65535).astype(np.uint16)
    kind, size = t[:, 2].astype(np.uint8), np.clip(np.round(t[:, 3] * 128), 1, 255).astype(np.uint8)
    turn = np.round(t[:, 4] / (2 * np.pi) * 255).astype(np.uint8)
    raw = b"UNKN" + struct.pack("<HHHff", w, hh, len(t), lo, hi) + (d & 255).astype(np.uint8).tobytes() + (d >> 8).astype(np.uint8).tobytes()
    raw += b"".join(a.tobytes() for a in ((tx & 255).astype(np.uint8), (tx >> 8).astype(np.uint8), (ty & 255).astype(np.uint8), (ty >> 8).astype(np.uint8), kind, size, turn))
    return zlib.compress(raw, 9)


def look(h, col, path):
    """A quick look at the sculpture: lit from the north-west."""
    gx, gy = np.gradient(h, 1 / PX, axis=1), np.gradient(h, 1 / PX, axis=0)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = np.array([-.55, -.5, .67])
    lit = np.clip(n @ s, 0, 1)[..., None] * 1.25 + .22
    img = np.where((h < 0)[..., None], col * .8 + np.array([.02, .06, .1]), col * lit)
    Image.fromarray((np.clip(img, 0, 1) ** .92 * 255).astype(np.uint8)).save(path)


def sculpt(preview=None):
    t0 = time.time()

    def say(s):
        print(f"  {time.time() - t0:5.0f}s  {s}", flush=True)
    book = json.loads((ROOT / "saga" / "state" / "places.json").read_text(encoding="utf-8"))
    places, sights = book["places"], book.get("sights", [])
    xs, ys = X0 + (np.arange(W) + .5) / PX, Y0 + (np.arange(H) + .5) / PX
    X, Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    h, m = raise_land(X, Y, places)
    say("the land is up")
    riv = rivers(places, sights)
    wend = riv["wend"]
    m["marsh"] = float(wend[2][np.argmin(np.hypot(*(wend[0] - np.array((358, 58), np.float32)).T))]) + .06
    # rain, at half the resolution; none on the sea floor, less where people plough
    hw, hh = W // 2, H // 2
    lo = resize(h, hw, hh)
    keep = resize(np.clip(.09 + 1.1 * m["mount"] + .5 * m["hills"] + .55 * m["hillc"], 0, 1) * (m["sea"] > 1), hw, hh)
    # first the great valleys (coarse), then the gullies in them (fine)
    qw, qh = hw // 2, hh // 2
    big = resize(lo, qw, qh)
    cut, _ = rain(big, resize(keep, qw, qh), 500000, 5, 64)
    wet = lo + resize(cut - big, hw, hh)
    wet, flow = rain(wet, keep, 240000 if DRAFT else 1300000)
    wet = slump(wet, 1.15 / (PX / 2) * 1.35, 10)
    d = wet - lo
    d[:3], d[-3:], d[:, :3], d[:, -3:] = 0, 0, 0, 0
    h = h + resize(d, W, H)
    flow = np.maximum(resize(blur(flow, 1), W, H), 0)
    say("it has rained")
    crisp = .5 * ridged(X / 5.2, Y / 5.2, 4, 601) + .5 * fbm(X / 1.7, Y / 1.7, 3, 607)
    gx, gy = np.gradient(h, 1 / PX, axis=1), np.gradient(h, 1 / PX, axis=0)
    steep = smooth(.35, 1.1, np.hypot(gx, gy))
    h = h + (crisp - .25) * (.08 + 1.1 * steep * m["mount"] + .5 * m["rock"] * steep) * (m["sea"] > .5)
    h = cut_water(h, X, Y, riv, m)
    h = seat(h, X, Y, m, places, sights)
    dd, _ = along(X, Y, points(B._open_curve(HOLLOWAY)), 6)  # the Holloway, worn down between its banks
    h += (smooth(.9, 1.4, dd) * smooth(2.6, 1.6, dd) * .30 - smooth(.95, .4, dd) * .32) * (h > 1.4) * (1 - m["wet"]) * (1 - m["rock"])
    h = h.astype(np.float32)
    say("the water is in")
    col, slope = paint(h, X, Y, m, flow, riv, places, sights)
    say("it is painted")
    trees = plant(h, X, Y, m, slope, riv, places, sights)
    say(f"{len(trees)} trees, hedges, walls and reeds: " + ", ".join(str(int((trees[:, 2] == k).sum())) for k in range(6)))

    # the coarse heights the ground is built from, and the fine relief left over
    gw, gh = 680, 510
    coarse = np.asarray(Image.fromarray(h).resize((gw, gh), Image.BOX), np.float32)
    # map.js reads the heights with smooth (linear) sampling, cell centres on cell centres: the grain is what that misses
    fw, fh = (1120, 840) if DRAFT else (2048, 1536)
    fine = np.asarray(Image.fromarray(h).resize((fw, fh), Image.BOX), np.float32)
    left = fine - np.asarray(Image.fromarray(coarse).resize((fw, fh), Image.BILINEAR), np.float32)
    k = 1.6                                                   # the grain's reach either way, in the map's units of height
    grain = np.clip(128 + np.sign(left) * np.sqrt(np.clip(np.abs(left) / k, 0, 1)) * 127, 0, 255).astype(np.uint8)  # finer steps near level
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "country.bin").write_bytes(pack(coarse, trees, gw, gh))
    Image.fromarray(grain).convert("RGB").save(OUT / "grain.webp", quality=88, method=6)
    g = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((1200, 900) if DRAFT else (2048, 1536), Image.LANCZOS)
    g.filter(ImageFilter.UnsharpMask(1.2, 60, 0)).save(OUT / "ground.webp", quality=80, method=6)
    r1 = lambda a, n=2: [round(float(v), n) for v in a]
    atlas = {
        "_about": "Written by engine/atlas.py (the sculptor); never by hand. The ground's extent [x0, y0, x1, y1] in the map's units, the rivers "
                  "(points, half width and level at each, source to mouth), the still waters, and the opening camera map.js and the build share.",
        "extent": [X0, Y0, X1, Y1], "grain": k, "day": DAY, "camera": CAMERA,
        "rivers": [{"p": [r1(p) for p in pts[::2]] + [r1(pts[-1])], "w": r1(list(half[::2]) + [half[-1]]), "l": r1(list(level[::2]) + [level[-1]], 3)} for pts, half, level in riv.values()],
        "waters": [{"at": [196, 130.5], "r": [20, 11.5], "l": TARN}, {"at": list(MARSH_AT), "r": [MARSH_R + 4, MARSH_R * .85], "l": round(m["marsh"], 3)}],
        "steps": [r1(p) for p in STEPS], "ways": [{"p": [r1(p) for p in points(B._open_curve(c), 5)], "w": w, "k": a} for c, w, _, a in WAYS],
        "villages": [list(v) for v in VILLAGES], "farms": [list(v) for v in FARMS],
    }
    (OUT / "atlas.json").write_text(json.dumps(atlas, separators=(",", ":")) + "\n", encoding="utf-8")
    for f in ("country.bin", "ground.webp", "grain.webp", "atlas.json"):
        say(f"{f}: {(OUT / f).stat().st_size / 1024:.0f} KB")
    if preview:
        Path(preview).mkdir(parents=True, exist_ok=True)
        look(h, col, Path(preview) / "look.png")
        print(f"  heights {h.min():.1f} to {h.max():.1f}; at places: " + ", ".join(f"{p['id']} {h[int((p['y'] - Y0) * PX), int((p['x'] - X0) * PX)]:.1f}" for p in places))


def main():
    if "--still" in sys.argv:
        atlas = json.loads((OUT / "atlas.json").read_text(encoding="utf-8"))
        atlas["camera"] = CAMERA                               # a camera moved here needs no new sculpture
        (OUT / "atlas.json").write_text(json.dumps(atlas, separators=(",", ":")), encoding="utf-8")
        sys.exit(subprocess.call(["node", str(ROOT / "engine" / "site" / "still.js"), str(OUT / "country.webp")]))
    sculpt(sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None)


if __name__ == "__main__":
    main()
