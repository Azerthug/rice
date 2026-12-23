"""AXOLOTLS: ASCII animated wallpaper, axolotls swimming in 3D in the dark.

An original creation of the rice (no code taken from elsewhere). Rendered at 1920x1200,
as a perfect loop: the frame at t and at t + LOOP is the same (up to rounding).

usage: render.py OUTPUT.mp4 OUTPUT.png
       render.py --test FOLDER [times…]   (a few still frames, for tuning)

How it works:
- each axolotl is a real 3D model: a spine that waves from side to side, an elliptical
  cross-section all along it (wide flat head, body, blade-shaped tail), fins, four legs,
  two eyes, a smiling mouth, and three feathery gills on each side;
- it is covered with points, placed in space (looping paths, towards the camera and
  away from it), then a perspective camera projects them onto the screen;
- the screen is a grid of 213 x 80 cells of 9 x 15 pixels; in each cell, the nearest
  point wins (depth buffer) and gives its letter and color;
- light comes from above; the distance fades into a bluish fog;
- the skin is written with the letters of the word "axolotl", stuck to the animal;
- a glow (blur added to the image) gives the neon look.
"""
import os
import subprocess
import sys
from multiprocessing import get_context
from pathlib import Path

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"                     # one core per process

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf"
W, H = 1920, 1200
CW, CH = 9, 15                                # size of a cell (pixels)
COLS, ROWS = W // CW, H // CH                 # 213 x 80
FPS = 30
LOOP = 40.0                                   # loop length (seconds)
STILL = 25.0                                  # time of the still image (two big ones up front)
F = 1500.0                                    # camera focal length (pixels)
TAU = 2 * np.pi

# ── Letters ──────────────────────────────────────────────────────────
NAME = "axolotl"
CHARS = " .:-=+*'`,_~^|/\\()<>{}o0O°·•●@#%&" + "".join(sorted(set(NAME)))
IDX = {c: i for i, c in enumerate(CHARS)}
LETTERS = np.array([IDX[c] for c in NAME])


def atlas():
    """one image (15 x 9, levels from 0 to 1) per letter"""
    font = ImageFont.truetype(FONT, 15)
    out = np.zeros((len(CHARS), CH, CW), np.float32)
    for i, c in enumerate(CHARS):
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((CW / 2, 11.5), c, font=font, fill=255, anchor="ms")
        out[i] = np.asarray(im, np.float32) / 255
    return out


GLYPHS = atlas()


def line_char(ang):
    """letter for a stroke at angle ang (degrees, 0 = horizontal)"""
    ang = np.asarray(ang) % 180
    return np.select([(ang < 22) | (ang > 158), ang < 68, ang < 112], [IDX["-"], IDX["/"], IDX["|"]], IDX["\\"])


def smile_char(ang):
    """smile: "_" in the middle, corners turned up as / and \\"""
    ang = np.asarray(ang) % 180
    return np.select([(ang < 18) | (ang > 162), ang < 90], [IDX["_"], IDX["/"]], IDX["\\"])


def frond_char(ang):
    """gill feathers: solid strokes (signs that are too thin look like a dark hole up close)"""
    ang = np.asarray(ang) % 180
    return np.select([(ang < 25) | (ang > 155), ang < 65, ang < 115], [IDX["~"], IDX["/"], IDX["|"]], IDX["\\"])


# ── Colors ───────────────────────────────────────────────────────────
def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


SKINS = {   # dark, mid, light, gills, feathers, fin
    "pink":  [rgb(c) for c in ("#7a2148", "#ff97b8", "#fff2f6", "#ff1f5f", "#ff6a98", "#e0608e")],
    "peach": [rgb(c) for c in ("#7a3418", "#ffae7a", "#fff6e8", "#ff3b3b", "#ff8a66", "#e8875a")],
    "lilac": [rgb(c) for c in ("#3f2770", "#bba2ff", "#f4efff", "#ff3f9f", "#ff86c8", "#9f7fe9")],
    "gold":  [rgb(c) for c in ("#7a5410", "#ffd27a", "#fff8e0", "#ff5a3a", "#ff9a6a", "#e8b860")],
}
FOG = rgb("#0c1428")                          # the distance fades towards this night blue
LIGHT = np.array([-0.35, 0.85, -0.4]) / np.linalg.norm([-0.35, 0.85, -0.4])


def shade(skin, b):
    """color for a brightness b (0 dark … 1 highlight)"""
    dark, mid, light = skin[:3]
    b = np.clip(b, 0, 1)[..., None]
    lo = dark + (mid - dark) * np.clip(b / 0.6, 0, 1)
    return np.where(b < 0.6, lo, mid + (light - mid) * np.clip((b - 0.6) / 0.4, 0, 1))


def fog(col, z):
    """fog: the further away, the darker and bluer"""
    k = np.clip((24.0 - z) / 19.0, 0.3, 1.0)[..., None]
    return col * k ** 1.2 + FOG * (1 - k) * 0.8


# ── Shape of an axolotl (local frame, length 1) ──────────────────────
# x towards the head, y up, z to its left. s: 0 at the snout, 1 at the tail tip.
def snout(s, r):
    return r * np.sqrt(np.clip(1 - ((0.1 - s) / 0.1) ** 2, 0, 1))


KS = [0.1, 0.15, 0.19, 0.23, 0.3, 0.45, 0.55, 0.75, 0.9, 1.0]


def ry(s):
    """half-height: flat head, round body, tapering tail"""
    return np.where(s < 0.1, snout(s, 0.082),
                    np.interp(s, KS, [0.082, 0.08, 0.066, 0.068, 0.076, 0.07, 0.06, 0.038, 0.015, 0.0]))


def rz(s):
    """half-width: very wide head, tail flattened into a blade"""
    return np.where(s < 0.1, snout(s, 0.122),
                    np.interp(s, KS, [0.122, 0.116, 0.068, 0.07, 0.078, 0.064, 0.04, 0.02, 0.008, 0.0]))


def fin_up(s):
    return 0.06 * np.sin(np.pi * np.clip((s - 0.3) / 0.71, 0, 1)) ** 0.7


def fin_down(s):
    return 0.045 * np.sin(np.pi * np.clip((s - 0.55) / 0.46, 0, 1)) ** 0.7


def lip(s):
    """lip height (as a fraction of the half-height): rises towards the corners"""
    return -(0.36 - 0.14 * np.clip(s / 0.1, 0, 1.3) ** 2)


class Axolotl:
    """a swimmer on a closed path (tilted ellipse), covered `laps` times per loop"""

    def __init__(self, skin, size, center, radii, laps, phase, tilt, seed):
        self.skin, self.size, self.seed = SKINS[skin], size, seed
        self.c, self.r = np.array(center, float), np.array(radii, float)
        self.laps, self.phase, self.tilt = laps, phase, tilt

    def angle(self, t):
        """progress along the path: in bursts (push, then glide), 3 times per lap"""
        w = TAU * self.laps / LOOP
        u = w * t + TAU * self.phase
        a = u + 0.2 * np.sin(3 * u + self.seed * 9)
        return a, w * (1 + 0.6 * np.cos(3 * u + self.seed * 9))       # angle, and its speed

    def speed(self, t):
        """1: average pace; from 0.4 (glide) to 1.6 (push)"""
        return self.angle(t)[1] / (TAU * self.laps / LOOP)

    def where(self, t):
        """position in space, and its derivative (velocity)"""
        a, w = self.angle(t)
        rx, ry_, rz_ = self.r
        bw = TAU * 3 / LOOP
        p = self.c + np.array([rx * np.sin(a),
                               ry_ * np.sin(2 * a + self.tilt) + 0.08 * np.sin(bw * t + self.seed * 7),
                               rz_ * np.cos(a)])
        v = np.array([rx * w * np.cos(a),
                      ry_ * 2 * w * np.cos(2 * a + self.tilt) + 0.08 * bw * np.cos(bw * t + self.seed * 7),
                      -rz_ * w * np.sin(a)])
        return p, v

    def frame(self, t):
        """position, orientation (columns: forward, up, left) and current turn"""
        p, v = self.where(t)
        f = v / np.linalg.norm(v)
        u = np.array([0.0, 1.0, 0.0]) - f[1] * f
        u /= np.linalg.norm(u)
        left = np.cross(u, f)
        _, v2 = self.where(t + 0.25)
        turn = float(np.clip(np.cross(v, v2)[1] / (np.dot(v, v) * 0.25 + 1e-9) * 0.35, -0.6, 0.6))
        roll = -turn * 1.1                    # it leans into turns
        u, left = u * np.cos(roll) + left * np.sin(roll), left * np.cos(roll) - u * np.sin(roll)
        return p, np.stack([f, u, left], 1), turn



# ── Parts of the model: each one adds points ready to draw ──
# role: 0 lit surface, 1 stroke, 3 smile, 4 fin,
#       5 eye, 7 gill feather, 8 gill stalk
class Batch:
    def __init__(self):
        self.parts = []

    def add(self, P, N, ch, col, kind, edge=True):
        P = np.asarray(P, np.float64).reshape(-1, 3)
        n = len(P)

        def fit(x, width):                     # one value for all, or one per point
            x = np.asarray(x)
            shape = (n, width) if width else (n,)
            return x.reshape(shape) if x.size == np.prod(shape) else np.broadcast_to(x, shape)

        self.parts.append((P, fit(N, 3), fit(ch, 0), fit(col, 3), np.full(n, kind), np.full(n, edge)))

    def arrays(self):
        return [np.concatenate(x) for x in zip(*self.parts)]


def spine(ax, t, turn, s):
    """spine: side-to-side swimming wave + bending in turns"""
    beat = TAU * (22 * t / LOOP + ax.seed)
    amp = 0.03 + 0.035 * ax.speed(t)           # the tail beats harder during pushes
    z = amp * s ** 1.6 * np.sin(beat - 7.0 * s) - turn * s ** 2 * 0.5 + 0.012 * np.sin(beat * 0.5) * (1 - s)
    y = 0.01 * np.sin(beat * 0.5 + 1 - 3 * s) * s
    return np.stack([0.42 - s, y, z], -1)


def spine_frame(C):
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    U = np.array([0, 1.0, 0]) - T[:, 1:2] * T
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    Z = np.cross(U, T)
    return -T, U, Z                            # T towards the head


def body(b, ax, t, turn, ns, na):
    sk = ax.skin
    s = np.linspace(0, 1, ns) ** 1.15          # more points towards the head
    C = spine(ax, t, turn, s)
    T, U, Z = spine_frame(C)
    a = np.linspace(-np.pi, np.pi, na, endpoint=False)
    S, A = np.meshgrid(s, a, indexing="ij")
    k = np.repeat(np.arange(ns)[:, None], na, 1)
    hy, hz = ry(S), rz(S)
    sin, cos = np.sin(A), np.cos(A)
    P = C[k] + U[k] * (hy * sin)[..., None] + Z[k] * (hz * cos)[..., None]
    # normal: ellipse of the cross-section, + a forward part where the body widens
    dr = np.gradient((ry(s) + rz(s)) / 2, s)[k]
    Nn = U[k] * (sin / np.maximum(hy, 1e-4))[..., None] + Z[k] * (cos / np.maximum(hz, 1e-4))[..., None]
    Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
    Nn = Nn + T[k] * np.clip(dr, -3, 3)[..., None] * 0.9
    S, A, sin, cos = S.ravel(), A.ravel(), sin.ravel(), cos.ravel()
    # texture: letters stuck to the skin, costal grooves on the flanks, freckles
    patch = np.floor(S * 150).astype(np.int64) * 92821 + np.floor((A + np.pi) / TAU * 44).astype(np.int64) * 68917
    ci = ((patch ^ (patch >> 7)) * 2654435761 >> 11) % len(NAME)       # random letter, fixed on the skin
    tone = np.zeros_like(S)
    groove = (S > 0.21) & (S < 0.5)
    tone -= np.where(groove, 0.22 * (0.5 + 0.5 * np.cos(TAU * (S - 0.21) * 38)) ** 6 * np.abs(cos), 0)
    h = (np.floor(S * 95).astype(int) * 7919 + np.floor((A + np.pi) * 7).astype(int) * 104729
         + int(ax.seed * 1e4)) % 997
    tone -= np.where((h < 30) & (sin > 0.2) & (S < 0.6), 0.3, 0)       # freckles
    tone += np.where(sin < -0.4, 0.08, 0)                               # lighter belly
    b.add(P, Nn, LETTERS[ci], np.stack([tone] * 3, -1), 0)
    # the smile: a line on the lip, from one corner to the other through the snout
    u = np.linspace(-1, 1, 600)
    ph = np.sign(u) * np.abs(u) ** 0.5        # points evenly spaced along the line
    ms = 0.004 + 0.105 * ph ** 2
    kk = np.clip(np.searchsorted(s, ms), 0, ns - 1)
    sa = lip(ms)
    ca = np.sign(ph) * np.sqrt(1 - sa ** 2)
    line_pts = (C[kk] + U[kk] * (ry(ms) * sa * 1.05)[:, None] + Z[kk] * (rz(ms) * ca * 1.05)[:, None]
                + T[kk] * (0.012 * np.clip(1 - ms / 0.1, 0, 1))[:, None])    # slightly forward at the snout
    smile = sk[0] * 0.75
    b.add(line_pts, np.gradient(line_pts, axis=0), IDX["_"], smile, 3, False)     # direction: for the letter
    return C, T, U, Z, s


def fins(b, ax, C, T, U, s, ns):
    for up in (True, False):
        fs = np.linspace(0.3 if up else 0.55, 1, max(10, ns // 2))
        v = np.linspace(0, 1, max(4, ns // 26))
        FS, V = np.meshgrid(fs, v, indexing="ij")
        k = np.clip(np.searchsorted(s, FS), 0, len(s) - 1)
        h = fin_up(FS) if up else fin_down(FS)
        off = (ry(FS) * 0.9 + V * h) * (1 if up else -1)
        P = C[k] + U[k] * off[..., None]
        Nn = np.cross(U[k], T[k])
        ray = ((FS * 45) % 1) < 0.35                    # fin rays
        ch = np.where(V > 0.84, IDX["~"], np.where(ray, IDX["|"], np.where(V < 0.3, IDX[":"], IDX["."])))
        lum = (0.45 + 0.4 * V + 0.25 * ray)[..., None] * ax.skin[5]
        b.add(P, Nn, ch, lum, 4, False)


def tube(b, pts, rad, n_len, n_round, kind=0, col=np.zeros(3), edge=True):
    """tube-shaped limb along pts (local), radii rad"""
    pts, rad = np.asarray(pts, float), np.asarray(rad, float)
    u = np.linspace(0, len(pts) - 1, n_len)
    i = np.clip(u.astype(int), 0, len(pts) - 2)
    f = (u - i)[:, None]
    C = pts[i] * (1 - f) + pts[i + 1] * f
    R = rad[i] * (1 - f[:, 0]) + rad[i + 1] * f[:, 0]
    D = pts[i + 1] - pts[i]
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    ref = np.where(np.abs(D[:, 1:2]) > 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    A1 = np.cross(D, ref)
    A1 /= np.linalg.norm(A1, axis=1, keepdims=True)
    A2 = np.cross(D, A1)
    a = np.linspace(0, TAU, n_round, endpoint=False)
    Nn = A1[:, None] * np.cos(a)[None, :, None] + A2[:, None] * np.sin(a)[None, :, None]
    P = C[:, None] + Nn * R[:, None, None]
    b.add(P, Nn, IDX["o"], col, kind, edge)


def line(b, pts, n, col, kind):
    """thin stroke in space; the letter will follow its slope on screen"""
    pts = np.asarray(pts, float)
    u = np.linspace(0, len(pts) - 1, n)
    i = np.clip(u.astype(int), 0, len(pts) - 2)
    f = (u - i)[:, None]
    b.add(pts[i] * (1 - f) + pts[i + 1] * f, pts[i + 1] - pts[i], IDX["-"], col, kind, False)


def at(C, U, Z, s_arr, s, up, side):
    k = int(np.clip(np.searchsorted(s_arr, s), 0, len(s_arr) - 1))
    return C[k] + U[k] * up * ry(s) + Z[k] * side * rz(s), k


SPHERE_CACHE = {}


def sphere(m):
    if m not in SPHERE_CACHE:
        g = np.arange(m) + 0.5
        ph, th = np.arccos(1 - 2 * g / m), np.pi * (1 + 5 ** 0.5) * g
        SPHERE_CACHE[m] = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], -1)
    return SPHERE_CACHE[m]


def limbs(b, ax, t, C, T, U, Z, s, detail):
    sk = ax.skin
    # ── eyes: small dark shiny spheres, on top of the sides of the head ──
    sph = sphere(max(60, int(700 * detail ** 2)))
    for side in (1, -1):
        e, _ = at(C, U, Z, s, 0.06, 0.52, side * 0.8)
        b.add(e + sph * 0.014, sph, IDX["●"], np.zeros(3), 5, False)
    # ── legs: folded back while swimming, they paddle gently ──
    paddle = TAU * (11 * t / LOOP + ax.seed)
    for s0, l1, l2 in ((0.235, 0.075, 0.06), (0.47, 0.07, 0.055)):
        for side in (1, -1):
            root, k = at(C, U, Z, s, s0, -0.45, side * 0.85)
            sw = 0.35 * np.sin(paddle + side * 1.6 + s0 * 8)
            d1 = -T[k] * (0.55 + 0.2 * sw) - U[k] * 0.6 + Z[k] * side * (0.55 - 0.2 * sw)
            d1 /= np.linalg.norm(d1)
            knee = root + d1 * l1
            d2 = -T[k] * (0.85 - 0.3 * sw) - U[k] * 0.25 + Z[k] * side * 0.2
            d2 /= np.linalg.norm(d2)
            foot = knee + d2 * l2
            tube(b, [root, knee, foot], [0.024, 0.017, 0.013], max(8, int(45 * detail)), max(6, int(16 * detail)))
            for f in range(4):                 # toes
                d3 = d2 + Z[k] * side * (f - 1.5) * 0.45 + U[k] * 0.1
                d3 /= np.linalg.norm(d3)
                line(b, [foot, foot + d3 * 0.03], max(3, int(10 * detail)), shade(sk, np.array(0.85)), 1)
    # ── gills: three feathery stalks on each side, waving ──
    sway = TAU * (13 * t / LOOP + ax.seed)
    flare = 0.15 * (1.6 - ax.speed(t))        # gills spread wider while gliding
    for side in (1, -1):
        for m_, (up, d_up, d_out, length) in enumerate(((0.75, 0.8, 0.45, 0.145), (0.35, 0.25, 0.8, 0.14),
                                                         (-0.05, -0.3, 0.72, 0.125))):
            base, k = at(C, U, Z, s, 0.155, up, side * 0.8)
            p, pts = base.copy(), [base.copy()]
            for st in range(10):
                wob = 0.25 * np.sin(sway - st * 0.5 + m_ + side)
                d = -T[k] * (0.75 + 0.04 * st - flare) + U[k] * (d_up + wob * 0.6) + Z[k] * side * (d_out + wob * 0.3 + flare)
                p = p + d / np.linalg.norm(d) * length / 10
                pts.append(p.copy())
            pts = np.array(pts)
            # stalk: a few thin strokes side by side (closer = more strokes)
            for off in np.linspace(-0.004, 0.004, 1 + 2 * int(detail > 0.7)):
                line(b, pts + U[k] * off, max(10, int(70 * detail)), sk[3], 8)
            for st in range(2, 11):            # feathers, longer in the middle of the stalk
                d = pts[st] - pts[st - 1]
                d /= np.linalg.norm(d)
                size = np.sin(np.pi * st / 11.5)
                perp = np.cross(d, T[k])
                perp /= np.linalg.norm(perp) + 1e-9
                for sgn in (1, -1):
                    fl = d * 0.75 + perp * sgn * 0.66 + U[k] * 0.1 * np.sin(TAU * 20 * t / LOOP + st)
                    fl /= np.linalg.norm(fl)
                    line(b, [pts[st], pts[st] + fl * 0.036 * (0.4 + size)], max(3, int(12 * detail)),
                         sk[4] * (0.7 + 0.3 * size), 7)


def model(ax, t):
    """all the points of an axolotl at time t, placed in space"""
    pos, R, turn = ax.frame(t)
    dist = round(max(float(pos[2]), 0.5), 5)   # rounded: same detail at t and t + LOOP
    px = F * ax.size / dist                    # apparent length on screen (pixels)
    detail = float(np.clip(px / 900, 0.25, 1.6))
    ns, na = int(np.clip(px / 2.6, 50, 700)), int(np.clip(px / 3.6, 24, 320))
    b = Batch()
    C, T, U, Z, s = body(b, ax, t, turn, ns, na)
    fins(b, ax, C, T, U, s, ns)
    limbs(b, ax, t, C, T, U, Z, s, detail)
    P, Nn, ch, col, kind, edge = b.arrays()
    return pos + (P * ax.size) @ R.T, Nn @ R.T, ch, col, kind, edge


def light(ax, Pw, Nw, ch, col, kind):
    """final letter and color of each point"""
    sk = ax.skin
    n = Nw / (np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-9)
    view = -Pw / np.linalg.norm(Pw, axis=1, keepdims=True)
    lam = np.clip(n @ LIGHT, 0, 1)
    fill = np.clip((n * view).sum(1), 0, 1)
    half = LIGHT + view
    half /= np.linalg.norm(half, axis=1, keepdims=True)
    spec = np.clip((n * half).sum(1), 0, 1) ** 28
    b = 0.3 + 0.48 * lam + 0.26 * fill ** 2 + 0.35 * spec
    out = col.astype(np.float32).copy()
    chars = ch.copy()
    m = kind == 0                              # skin
    bb = b[m] + col[m, 0]
    out[m] = shade(sk, bb)
    chars[m] = np.where(bb < 0.3, IDX["."], np.where(bb < 0.38, IDX[":"], np.where(bb < 0.46, IDX["+"], ch[m])))
    chars[m] = np.where((spec[m] > 0.8) & (ch[m] % 3 == 0), IDX["*"], chars[m])
    m = kind == 4                              # fins: a veil lit from both sides
    out[m] = col[m] * (0.55 + 0.45 * np.abs(n[m] @ LIGHT))[:, None]
    m = kind == 5                              # eyes: a glint where the light hits
    glint = spec[m] > 0.3
    out[m] = np.where(glint[:, None], [255, 250, 250], [48, 10, 30])
    chars[m] = np.where(glint, IDX["°"], IDX["●"])
    return chars, np.clip(out, 0, 255)


# ── Scenery: marine snow and bubbles, in 3D ──────────────────────────
rng = np.random.default_rng(11)
NSNOW = 520
SNOW = np.c_[rng.uniform(-9, 9, NSNOW), rng.uniform(-6, 6, NSNOW), rng.uniform(1.2, 16, NSNOW)]
SNOW_V = np.c_[rng.integers(-1, 2, NSNOW), rng.integers(1, 3, NSNOW)]      # laps per loop (x, y)
BUB = np.c_[rng.uniform(-6, 6, 26), rng.uniform(2.5, 13, 26), rng.uniform(0, 1, 26), rng.integers(1, 4, 26)]


def decor(t):
    x = (SNOW[:, 0] + 9 + SNOW_V[:, 0] * 18 * t / LOOP) % 18 - 9
    y = (SNOW[:, 1] + 6 - SNOW_V[:, 1] * 12 * t / LOOP) % 12 - 6          # the snow falls
    z = SNOW[:, 2]
    near = z < 3.5
    ch = [np.where(near, IDX["•"], np.where(z < 8, IDX["·"], IDX["."]))]
    col = [fog(np.tile(rgb("#c8b8d8"), (NSNOW, 1)) * np.where(near, 0.45, 0.75)[:, None], z)]
    P = [np.c_[x, y, z]]
    # bubbles rising and swaying; closer = bigger
    v = (BUB[:, 2] + BUB[:, 3] * t / LOOP) % 1
    bz = BUB[:, 1]
    P.append(np.c_[BUB[:, 0] + 0.15 * np.sin(TAU * (6 * t / LOOP + BUB[:, 2])), -6 + 12 * v, bz])
    ch.append(np.where(bz < 5, IDX["O"], np.where(bz < 9, IDX["o"], IDX["°"])))
    col.append(fog(np.tile(rgb("#b4dcff"), (len(BUB), 1)), bz))
    return np.concatenate(P), np.concatenate(ch), np.concatenate(col)


SCHOOL = [   # color, size, path center (x, y, z), radii (x, y, z), laps, start, tilt, seed
    Axolotl("lilac", 1.95, (-1.5, 2.6, 12.5), (6.0, 0.4, 2.0), 2, 0.15, 0.4, 0.11),
    Axolotl("pink", 1.95, (1.5, -2.8, 12.0), (6.0, 0.4, 2.0), 1, 0.6, 2.0, 0.71),
    Axolotl("lilac", 2.25, (-1.0, 1.3, 7.5), (4.4, 0.3, 2.0), 1, 0.1, 0.2, 0.83),
    Axolotl("peach", 2.5, (0.6, -1.25, 4.4), (3.0, 0.2, 1.3), 1, 0.85, 1.3, 0.47),
    Axolotl("pink", 2.6, (-0.2, 0.55, 3.4), (2.7, 0.2, 1.15), 1, 0.33, 0.9, 0.27),
    # this one passes in front while the big pink one is off screen (around 16 s)
    Axolotl("gold", 2.3, (0.3, -0.4, 6.0), (3.4, 0.2, 1.6), 1, 0.1, 2.6, 0.59),
]


# ── Rendering one frame ──────────────────────────────────────────────
def screen(P):
    z = P[:, 2]
    return W / 2 + F * P[:, 0] / z, H / 2 - F * P[:, 1] / z, z


def cells(t):
    """grid of letters and colors at time t"""
    acc = []
    P, ch, col = decor(t)
    keep = P[:, 2] > 0.6
    x, y, z = screen(P[keep])
    n = len(x)
    acc.append((x, y, z, ch[keep], col[keep], np.full(n, -1), np.zeros(n), np.zeros(n), np.zeros(n, bool)))
    for o, ax in enumerate(SCHOOL):
        Pw, Nw, ch, col, kind, edge = model(ax, t)
        keep = Pw[:, 2] > 0.6
        Pw, Nw, ch, col, kind, edge = Pw[keep], Nw[keep], ch[keep], col[keep], kind[keep], edge[keep]
        chars, out = light(ax, Pw, Nw, ch, col, kind)
        x, y, z = screen(Pw)
        for k_, fn in ((1, line_char), (8, line_char), (7, frond_char), (3, smile_char)):   # strokes: the letter follows the slope
            m = kind == k_
            if m.any():
                ex, ey, _ = screen(Pw[m] + Nw[m] * 0.05)
                chars[m] = fn(np.degrees(np.arctan2(-(ey - y[m]) * CW / CH, ex - x[m])))
        out = fog(out, z)
        bias = np.select([kind == 3, kind == 5], [0.03, 0.004], 0.0) * ax.size
        nproj = Nw - (Nw * Pw).sum(1, keepdims=True) * Pw / (Pw * Pw).sum(1, keepdims=True)
        acc.append((x, y, z - bias, chars, out, np.full(len(x), o), nproj[:, 0], nproj[:, 1], edge))
    x, y, z, ch, col, obj, nx, ny, edge = [np.concatenate(a) for a in zip(*acc)]
    i, j = np.floor(y / CH).astype(int), np.floor((x - 1) / CW).astype(int)
    ok = (i >= 0) & (i < ROWS) & (j >= 0) & (j < COLS)
    cell = (i * COLS + j)[ok]
    z, ch, col, obj, nx, ny, edge = z[ok], ch[ok], col[ok], obj[ok], nx[ok], ny[ok], edge[ok]
    order = np.lexsort((z, cell))              # per cell, from nearest to farthest
    first = order[np.r_[True, cell[order][1:] != cell[order][:-1]]]
    c = cell[first]
    g = {}
    for name, arr, fill in (("ch", ch, 0), ("obj", obj, -2), ("z", z, np.inf), ("nx", nx, 0.0),
                            ("ny", ny, 0.0), ("edge", edge, False)):
        out = np.full(ROWS * COLS, fill, dtype=np.asarray(arr).dtype if name != "z" else float)
        out[c] = arr[first]
        g[name] = out.reshape(ROWS, COLS)
    gcol = np.zeros((ROWS * COLS, 3), np.float32)
    gcol[c] = col[first]
    gcol = gcol.reshape(ROWS, COLS, 3)
    # outlines: a skin cell whose neighbour is empty or farther becomes a stroke
    border = np.zeros((ROWS, COLS), bool)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb_obj = np.roll(np.roll(g["obj"], di, 0), dj, 1)
        nb_z = np.roll(np.roll(g["z"], di, 0), dj, 1)
        border |= (g["obj"] >= 0) & (nb_obj != g["obj"]) & (nb_z > g["z"] + 0.15)
    border &= g["edge"]
    gx, gy = g["nx"], g["ny"]
    hor, ver = np.abs(gy) > 1.7 * np.abs(gx), np.abs(gx) > 1.7 * np.abs(gy)
    ech = np.where(hor, np.where(gy > 0, IDX["_"], IDX["-"]),
                   np.where(ver, np.where(gx > 0, IDX[")"], IDX["("]),
                            np.where(gx * gy > 0, IDX["/"], IDX["\\"])))
    gch = np.where(border, ech, g["ch"])
    gcol = np.where(border[..., None], np.minimum(gcol * 1.15, 255), gcol)
    return gch, gcol


def image(ch, col):
    img = GLYPHS[ch][..., None] * col[:, :, None, None, :] / 255     # (80, 213, 15, 9, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(ROWS * CH, COLS * CW, 3)
    return np.pad(img, ((0, H - ROWS * CH), (1, W - COLS * CW - 1), (0, 0)))


def render(t):
    img = image(*cells(t))
    # glow: two blurs added to the image (computed small, to be fast)
    base = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    small = base.resize((W // 4, H // 4), Image.BILINEAR)
    glow = 0.0
    for radius, gain in ((1.2, 0.9), (5, 0.6)):
        bl = small.filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BILINEAR)
        glow = glow + gain * np.asarray(bl, np.float32) / 255
    return (np.clip(img + glow, 0, 1) * 255).astype(np.uint8)


def check():
    """the loop is exact: same frame at t and t + LOOP, up to rounding
    (a few cells out of 17,000 may flip; from one frame to the next, hundreds change)"""
    for t in (0.0, 3.3, 17.2, 29.9):
        a = cells(t)[0]
        same = (a == cells(t + LOOP)[0]).mean()
        step = (a == cells(t + 1 / FPS)[0]).mean()
        assert 1 - same < 0.004 and 1 - same < (1 - step) / 5, f"inexact loop at t={t}"
    print("exact loop")


def main():
    if sys.argv[1] == "--test":
        out = Path(sys.argv[2])
        times = [float(a) for a in sys.argv[3:]] or [0.0, 7.0, 14.0, 21.0, 28.0, 35.0]
        for t in times:
            Image.fromarray(render(t)).save(out / f"t{t:04.1f}.png")
        return
    check()
    mp4, png = sys.argv[1:3]
    count = round(LOOP * FPS)
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
         "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-tune", "fastdecode", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    n = max(1, min(8, (os.cpu_count() or 2) - 2))
    with get_context("fork").Pool(n) as pool:
        for k, img in enumerate(pool.imap(render, [k / FPS for k in range(count)], chunksize=4)):
            if k == int(STILL * FPS):
                Image.fromarray(img).save(png)
            enc.stdin.write(img.tobytes())
            if k % 120 == 0:
                print(f"  {k}/{count}", flush=True)
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed")


if __name__ == "__main__":
    main()
