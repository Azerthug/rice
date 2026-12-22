"""AXOLOTL : fond d'écran animé en ASCII, des axolotls qui nagent dans le noir.

Création originale du rice (aucun code repris d'ailleurs). Rendu 1920x1200, en boucle
parfaite : l'image à t et à t + LOOP est exactement la même.

usage : render.py SORTIE.mp4 SORTIE.png
        render.py --test DOSSIER          (quelques images fixes, pour régler)

Principe :
- chaque axolotl est un modèle 2D « épais » : une colonne vertébrale qui ondule, un
  rayon le long de cette colonne (tête large, corps, queue fine), des nageoires, des
  pattes, et ses trois paires de branchies en plumeau ;
- l'écran est une grille de 213 x 80 cases de 9 x 15 pixels ; pour chaque case on
  regarde ce qu'il y a dessous (corps, nageoire, branchie…), on en déduit une lettre
  et une couleur ; l'ombrage imite un volume éclairé d'en haut ;
- les lettres du corps écrivent « axolotl » et suivent l'animal quand il bouge ;
- une lueur (flou ajouté à l'image) donne l'effet néon.
"""
import os
import subprocess
import sys
from multiprocessing import get_context
from pathlib import Path

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"                     # un cœur par processus

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf"
W, H = 1920, 1200
CW, CH = 9, 15                                # taille d'une case (pixels)
COLS, ROWS = W // CW, H // CH                 # 213 x 80
FPS = 30
LOOP = 40.0                                   # durée de la boucle (secondes)
STILL = 3.2                                   # instant de l'image fixe (le grand au centre)
TAU = 2 * np.pi

# ── Lettres ──────────────────────────────────────────────────────────
NAME = "axolotl"
CHARS = " .:-=+*'`,_~^|/\\()<>{}o0O°·•●@#%&" + "".join(sorted(set(NAME)))
IDX = {c: i for i, c in enumerate(CHARS)}


def atlas():
    """une image (15 x 9, niveaux de 0 à 1) par lettre"""
    font = ImageFont.truetype(FONT, 15)
    out = np.zeros((len(CHARS), CH, CW), np.float32)
    for i, c in enumerate(CHARS):
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((CW / 2, 11.5), c, font=font, fill=255, anchor="ms")
        out[i] = np.asarray(im, np.float32) / 255
    return out


GLYPHS = atlas()


# ── Couleurs ─────────────────────────────────────────────────────────
def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


SKINS = {   # sombre, moyen, clair, branchies, branchies (pointes), nageoire
    "rose":  [rgb(c) for c in ("#a03a62", "#ffa3c0", "#fff0f4", "#ff1f5f", "#ff5a8e", "#e0608e")],
    "peche": [rgb(c) for c in ("#a0502c", "#ffbb8a", "#fff6e8", "#ff3b3b", "#ff7a5c", "#e8875a")],
    "lilas": [rgb(c) for c in ("#5a3a90", "#c4aeff", "#f4efff", "#ff3f9f", "#ff7ac0", "#9f7fe9")],
}


def shade(skin, b):
    """couleur du corps pour une luminosité b (0 sombre … 1 reflet)"""
    dark, mid, light = skin[:3]
    b = np.clip(b, 0, 1)[..., None]
    lo = dark + (mid - dark) * np.clip(b / 0.62, 0, 1)
    return np.where(b < 0.62, lo, mid + (light - mid) * np.clip((b - 0.62) / 0.38, 0, 1))


# ── Le modèle d'un axolotl ───────────────────────────────────────────
# Repère local : longueur du corps = 1, tête vers +x, y vers le haut.
NS = 180
S = np.linspace(0, 1, NS)                     # 0 : museau, 1 : bout de la queue


def radius_up(s):
    """demi-hauteur du corps au-dessus de la colonne"""
    head = 0.108 * np.sqrt(np.clip(1 - ((0.1 - s) / 0.1) ** 2, 0, 1))
    body = np.interp(s, [0.1, 0.15, 0.185, 0.21, 0.27, 0.42, 0.52, 0.72, 0.9, 1.0],
                     [0.108, 0.104, 0.08, 0.074, 0.082, 0.078, 0.064, 0.04, 0.016, 0.0])
    return np.where(s < 0.1, head, body)


def radius_down(s):
    """sous la colonne : ventre un peu plus rond"""
    return radius_up(s) * np.interp(s, [0, 0.12, 0.3, 0.5, 1], [0.92, 1.0, 1.12, 1.0, 1.0])


def fin_up(s):
    """nageoire dorsale : naît au milieu du dos, haute sur la queue"""
    return 0.052 * np.sin(np.pi * np.clip((s - 0.3) / 0.71, 0, 1)) ** 0.7


def fin_down(s):
    return 0.04 * np.sin(np.pi * np.clip((s - 0.56) / 0.45, 0, 1)) ** 0.7


R_UP, R_DN, F_UP, F_DN = radius_up(S), radius_down(S), fin_up(S), fin_down(S)


class Axolotl:
    """un nageur : taille, couleur, trajet ; tout est périodique sur LOOP"""

    def __init__(self, length, y, direction, laps, phase, depth, skin, bob, seed):
        self.L, self.y0, self.dir, self.laps = length, y, direction, laps
        self.phase, self.depth, self.skin, self.bob, self.seed = phase, depth, SKINS[skin], bob, seed
        self.span = W + 2.6 * length          # trajet : entre et sort entièrement hors champ

    def pose(self, t):
        u = (self.phase + self.laps * t / LOOP) % 1
        x = -1.3 * self.L + u * self.span if self.dir > 0 else W + 1.3 * self.L - u * self.span
        a = TAU * (2 * t / LOOP + self.seed)
        y = self.y0 + self.bob * np.sin(a)
        tilt = -np.arctan(self.bob * 2 * TAU / LOOP * np.cos(a) / (self.span * self.laps / LOOP))
        return x, y, tilt                      # tilt : le nez suit la montée ou la descente

    def spine(self, t):
        """colonne vertébrale qui ondule (plus fort vers la queue)"""
        beat = TAU * (16 * t / LOOP + self.seed)
        y = 0.055 * S ** 1.7 * np.sin(beat - 6.2 * S) + 0.006 * np.sin(beat * 0.5)
        P = np.c_[0.42 - S, y]
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        N = np.c_[T[:, 1], -T[:, 0]]           # normale vers le haut
        return P, T, N

    def to_screen(self, p, t):
        x, y, tilt = self.pose(t)
        p = np.asarray(p, np.float64) * self.L
        c, s = np.cos(tilt), np.sin(tilt)
        px, py = p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c
        return np.stack([x + self.dir * px, y - py], -1)

    def to_local(self, q, t):
        x, y, tilt = self.pose(t)
        px, py = (q[..., 0] - x) * self.dir, -(q[..., 1] - y)
        c, s = np.cos(-tilt), np.sin(-tilt)
        return np.stack([px * c - py * s, px * s + py * c], -1) / self.L


# ── La grille de cases ───────────────────────────────────────────────
class Grid:
    def __init__(self):
        self.ch = np.zeros((ROWS, COLS), np.int32)
        self.col = np.zeros((ROWS, COLS, 3), np.float32)

    def put(self, mask, chars, colors):
        self.ch[mask] = chars[mask] if np.ndim(chars) else chars
        self.col[mask] = colors[mask] if np.ndim(colors) == 3 else colors

    def stroke(self, pts, char_of, color, step=3.0):
        """trace une ligne passant par pts (pixels) ; la lettre dépend de la pente"""
        pts = np.asarray(pts, np.float64)
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            n = max(2, int(np.hypot(*d) / step) + 1)
            ang = np.degrees(np.arctan2(-d[1] * CW / CH, d[0])) % 180
            c = IDX[char_of(ang)]
            for k in np.linspace(0, 1, n):
                x, y = a + k * d
                i, j = int(y // CH), int(x // CW)
                if 0 <= i < ROWS and 0 <= j < COLS:
                    self.ch[i, j] = c
                    self.col[i, j] = color

    def image(self):
        img = GLYPHS[self.ch][..., None] * self.col[:, :, None, None, :] / 255   # (80, 213, 15, 9, 3)
        img = img.transpose(0, 2, 1, 3, 4).reshape(ROWS * CH, COLS * CW, 3)
        return np.pad(img, ((0, H - ROWS * CH), (1, W - COLS * CW - 1), (0, 0)))


def line_char(ang):
    """lettre pour un trait d'angle ang (degrés, 0 = horizontal)"""
    return "-" if ang < 20 or ang > 160 else "/" if ang < 70 else "|" if ang < 110 else "\\"


def frond_char(ang):
    """plumes des branchies : traits doux"""
    return "~" if ang < 25 or ang > 155 else "'" if 55 <= ang <= 125 else "`" if ang > 90 else ","


# centres des 2 x 2 sous-échantillons de chaque case, en pixels
_jj, _ii = np.meshgrid(np.arange(COLS), np.arange(ROWS))
SUB = np.stack([np.stack([(_jj + fx) * CW, (_ii + fy) * CH], -1)
                for fx, fy in ((0.3, 0.27), (0.7, 0.27), (0.3, 0.73), (0.7, 0.73))], 2)


def blob(g, pts, rad, colors, fog, light_char=True):
    """membre charnu : une suite de segments (pixels) de rayons rad, ombrés comme un tube"""
    pts, rad = np.asarray(pts, np.float64), np.asarray(rad, np.float64)
    lo, hi = pts.min(0) - rad.max() - CH, pts.max(0) + rad.max() + CH
    i0, i1 = max(0, int(lo[1] // CH)), min(ROWS, int(hi[1] // CH) + 1)
    j0, j1 = max(0, int(lo[0] // CW)), min(COLS, int(hi[0] // CW) + 1)
    if i0 >= i1 or j0 >= j1:
        return
    q = SUB[i0:i1, j0:j1]                      # (r, c, 4, 2)
    best = np.full(q.shape[:3], np.inf)
    vec = np.zeros(q.shape)
    ang = np.zeros(q.shape[:3])
    for a, b, ra, rb in zip(pts[:-1], pts[1:], rad[:-1], rad[1:]):
        d = b - a
        h = np.clip(((q - a) * d).sum(-1) / max((d * d).sum(), 1e-9), 0, 1)
        v = q - (a + h[..., None] * d)
        r = ra + (rb - ra) * h
        f = np.linalg.norm(v, axis=-1) / r      # < 1 : dedans
        take = f < best
        best = np.where(take, f, best)
        vec = np.where(take[..., None], v / r[..., None], vec)
        ang = np.where(take, np.degrees(np.arctan2(-d[1] * CW / CH, d[0])) % 180, ang)
    inside = best < 1
    cov = inside.mean(2)
    m = inside.sum(2).clip(1)
    vy = np.where(inside, -vec[..., 1], 0).sum(2) / m             # vers le haut
    z = np.sqrt(np.clip(1 - np.where(inside, best, 0).sum(2) / m, 0, 1) * 1.0)
    b = np.clip(0.25 + 0.5 * vy + 0.55 * z, 0, 1)
    col = colors(b) * fog
    ramp = np.array([IDX[c] for c in ".:=+*o%#"])
    ch = ramp[np.clip((b * len(ramp)).astype(int), 0, len(ramp) - 1)]
    edge = (cov > 0) & (cov < 0.6)
    ech = np.vectorize(lambda a_: IDX[line_char(a_)])(ang[..., 0])
    ch = np.where(edge, ech, ch)
    view = g.ch[i0:i1, j0:j1], g.col[i0:i1, j0:j1]
    sel = cov > 0.24
    view[0][sel], view[1][sel] = ch[sel], col[sel]


def draw_axolotl(g, ax, t):
    sk, L, depth = ax.skin, ax.L, ax.depth
    fog = 0.55 + 0.45 * depth                  # les lointains sont plus sombres
    P, T, N = ax.spine(t)
    x, y, _ = ax.pose(t)
    if x < -0.8 * L or x > W + 0.8 * L:
        return
    i0, i1 = max(0, int((y - 0.6 * L) // CH)), min(ROWS, int((y + 0.6 * L) // CH) + 1)
    j0, j1 = max(0, int((x - 0.75 * L) // CW)), min(COLS, int((x + 0.75 * L) // CW) + 1)
    if i0 >= i1 or j0 >= j1:
        return
    q = ax.to_local(SUB[i0:i1, j0:j1], t)      # (r, c, 4, 2)
    flat = q.reshape(-1, 2)

    # point de la colonne le plus proche, puis position par rapport à lui
    d2 = ((flat[:, None, :] - P[None]) ** 2).sum(-1)
    k = d2.argmin(1)
    rel = flat - P[k]
    n = (rel * N[k]).sum(1)                    # hauteur au-dessus de la colonne
    a = (rel * T[k]).sum(1)                    # avance le long de la colonne
    ends = (np.abs(a) < 0.012) | ((k > 0) & (k < NS - 1))
    body = ends & (n <= R_UP[k]) & (n >= -R_DN[k])
    fin = ends & ~body & (((n > 0) & (n <= R_UP[k] + F_UP[k])) | ((n < 0) & (n >= -R_DN[k] - F_DN[k])))
    shp = (i1 - i0, j1 - j0, 4)
    rk = np.where(n >= 0, R_UP[k], R_DN[k]).reshape(shp)
    body, fin, n, s = body.reshape(shp), fin.reshape(shp), n.reshape(shp), S[k].reshape(shp)

    cov_b, cov_f = body.mean(2), fin.mean(2)
    nb, nf = body.sum(2).clip(1), fin.sum(2).clip(1)
    u = np.where(body, np.clip(n / np.maximum(rk, 1e-6), -1, 1), 0).sum(2) / nb
    ss = np.where(body, s, 0).sum(2) / nb
    sf = np.where(fin, s, 0).sum(2) / nf
    fh = np.where(fin, np.abs(n) - rk, 0).sum(2) / nf          # hauteur dans la nageoire

    legs_and_gills(g, ax, t, P, N, far=True, fog=fog)          # côté caché, derrière le corps

    gv = g.ch[i0:i1, j0:j1], g.col[i0:i1, j0:j1]

    def put(mask, ch, col):
        gv[0][mask], gv[1][mask] = ch[mask], col[mask]

    # ── nageoires : voile translucide, rayons fins, bord ondulé ──
    span = np.where(n.mean(2) > 0, F_UP[np.clip((sf * (NS - 1)).astype(int), 0, NS - 1)],
                    F_DN[np.clip((sf * (NS - 1)).astype(int), 0, NS - 1)]).clip(1e-6)
    ray = ((sf * L / CW * 0.5).astype(int) % 2 == 0)
    fb = 0.4 + 0.35 * (fh / span) + 0.15 * ray
    fcol = sk[5][None, None] * (fog * fb)[..., None]
    fch = np.where((cov_f > 0) & (cov_f < 0.7), IDX["~"], np.where(ray, IDX[":"], IDX["."]))
    put(cov_f > 0.24, fch, fcol)

    # ── corps : volume éclairé d'en haut et de face ──
    z = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    light = np.clip(0.55 * u + 0.8 * z, 0, 1)
    b = 0.3 + 0.7 * light ** 1.4
    b = b - 0.14 * np.clip((ss - 0.6) / 0.4, 0, 1)            # queue un peu plus sombre
    b = b + 0.06 * np.clip(-u - 0.4, 0, 1)                     # ventre clair
    col = shade(sk, b) * fog
    # lettres « axolotl » collées à la peau : elles suivent l'animal
    ci = ((ss * L / CW).astype(int) + (u * rk.mean(2) * L / CH).astype(int) * 3) % len(NAME)
    ch = np.array([IDX[c] for c in NAME])[ci]
    ch = np.where(b < 0.36, IDX[":"], np.where(b < 0.46, IDX["+"], ch))
    ch = np.where((b > 0.95) & ((ci % 3) == 0), IDX["*"], ch)  # quelques reflets
    # contour : lettre selon la forme du bord
    edge = (cov_b > 0) & (cov_b < 0.7)
    front = ss < 0.03                          # bout du museau
    slope = ~front & (ss < 0.085)              # front et menton arrondis
    ech = np.where(u > 0, IDX["_"], IDX["-"])
    ech = np.where(slope & (u > 0), IDX["/" if ax.dir > 0 else "\\"], ech)
    ech = np.where(slope & (u <= 0), IDX["\\" if ax.dir > 0 else "/"], ech)
    ech = np.where(front, IDX[")" if ax.dir > 0 else "("], ech)
    ch = np.where(edge, ech, ch)
    col = np.where(edge[..., None], shade(sk, np.full_like(b, 0.7)) * fog, col)
    put(cov_b > 0.24, ch, col)

    legs_and_gills(g, ax, t, P, N, far=False, fog=fog)         # côté visible
    face(g, ax, t, P, N, fog)


def at(P, N, s, n):
    """point local : abscisse s le long de la colonne, à la hauteur n"""
    k = int(np.clip(round(s * (NS - 1)), 0, NS - 1))
    return P[k] + n * N[k]


def face(g, ax, t, P, N, fog):
    L = ax.L
    # le sourire : de sous le museau, en remontant vers le coin de la bouche
    smile = [at(P, N, s_, n_) for s_, n_ in ((0.014, -0.022), (0.035, -0.04), (0.065, -0.043), (0.088, -0.028))]
    g.stroke(ax.to_screen(np.array(smile), t), lambda ang: "_" if ang < 15 or ang > 165 else line_char(ang),
             ax.skin[0] * fog * 1.2)
    # l'œil : noir, avec un petit reflet
    eye = ax.to_screen(at(P, N, 0.05, 0.034), t)
    i, j = int(eye[1] // CH), int(eye[0] // CW)
    if 0 < i < ROWS - 1 and 0 < j < COLS - 1:
        if L > 450:                            # orbite : la peau autour de l'œil s'assombrit
            g.col[i - 1:i + 2, j - 1:j + 2] *= 0.55
        g.ch[i, j], g.col[i, j] = IDX["●"], np.array([105, 28, 70], np.float32) * fog
        if L > 450 and i > 0:
            jj = j + (1 if ax.dir > 0 else -1)
            g.ch[i - 1, jj], g.col[i - 1, jj] = IDX["°"], np.array([255, 245, 250]) * fog


def legs_and_gills(g, ax, t, P, N, far, fog):
    sk, L = ax.skin, ax.L
    dim = 0.5 if far else 1.0

    # ── pattes : repliées le long du corps pendant la nage, avec quatre doigts ──
    paddle = TAU * (8 * t / LOOP + ax.seed + (0.5 if far else 0))
    for s0, l1, l2 in ((0.235, 0.08, 0.06), (0.47, 0.075, 0.055)):
        root = at(P, N, s0 + (0.015 if far else 0), -0.055)
        a1 = np.radians(240 + 12 * np.sin(paddle + s0 * 9))
        knee = root + l1 * np.array([np.cos(a1), np.sin(a1)])
        a2 = a1 - np.radians(40 + 10 * np.sin(paddle + 1 + s0 * 9))
        foot = knee + l2 * np.array([np.cos(a2), np.sin(a2)])
        for f in range(4):                                     # doigts
            af = a2 + np.radians(-48 + f * 30)
            toe = np.array([foot, foot + 0.028 * np.array([np.cos(af), np.sin(af)])])
            g.stroke(ax.to_screen(toe, t), line_char, shade(sk, np.array(0.8)) * dim * fog)
        leg = ax.to_screen(np.array([root, knee, foot]), t)
        blob(g, leg, np.array([0.03, 0.021, 0.016]) * L, lambda b: shade(sk, 0.2 + 0.75 * b) * dim, fog)

    # ── branchies : trois tiges de chaque côté, chacune en plumeau ──
    sway = TAU * (11 * t / LOOP + ax.seed)
    gills = ((0.15, 0.09, 146, 0.13), (0.17, 0.04, 178, 0.125), (0.165, -0.04, 214, 0.115))
    for m, (s0, n0, ang0, length) in enumerate(gills):
        if far:                                # de l'autre côté : seule la plus haute dépasse
            if m:
                continue
            s0, n0, ang0 = s0 + 0.03, n0 + 0.005, ang0 - 5
        wob = 7 * np.sin(sway + m * 0.9 + (1.3 if far else 0))
        p, ang, steps = at(P, N, s0, n0), np.radians(ang0 + wob), 10
        pts = []
        for st in range(steps + 1):
            pts.append(p.copy())
            p = p + length / steps * np.array([np.cos(ang), np.sin(ang)])
            ang += np.radians((-1.5, 1, 2)[m] + 1.5 * np.sin(sway + st * 0.6))   # légère courbure
        pts = np.array(pts)
        # plumes de part et d'autre de la tige, plus longues au milieu
        if L >= 260:
            every = 1 if L > 420 else 2
            for st in range(2, steps + 1, every):
                d = pts[st] - pts[st - 1]
                d /= np.linalg.norm(d)
                size = np.sin(np.pi * st / (steps + 1.5))
                for sgn in (1, -1):
                    rot = np.radians(sgn * 38 + 8 * np.sin(sway * 1.5 + st + m))
                    v = np.array([d[0] * np.cos(rot) - d[1] * np.sin(rot), d[0] * np.sin(rot) + d[1] * np.cos(rot)])
                    q = np.array([pts[st], pts[st] + v * 0.024 * (0.4 + size)])
                    g.stroke(ax.to_screen(q, t), frond_char, sk[4] * dim * fog * (0.6 + 0.4 * size))
        scr = ax.to_screen(pts, t)
        g.stroke(scr, line_char, sk[3] * dim * fog)
        if L >= 700:
            blob(g, scr, np.linspace(0.012, 0.005, len(scr)) * L,
                 lambda b: (sk[3] * (0.55 + 0.6 * b[..., None])).clip(0, 255) * dim, fog)


# ── Décor : bulles et particules ─────────────────────────────────────
rng = np.random.default_rng(7)
BUBBLES = [(rng.uniform(0.03, 0.97) * W, rng.uniform(0, 1), int(rng.integers(1, 4)), rng.uniform(0, 1))
           for _ in range(16)]
SNOW = np.c_[rng.uniform(0, 1, 170), rng.uniform(0, 1, 170), rng.integers(-1, 2, 170),
             rng.integers(1, 3, 170), rng.uniform(0.25, 1, 170)]


def decor(g, t):
    # neige marine : dérive lente, un nombre entier de tours par boucle
    for x, y, dx, dy, lum in SNOW:
        px = ((x + dx * t / LOOP) % 1) * COLS * CW
        py = ((y + dy * t / LOOP) % 1) * ROWS * CH
        i, j = int(py // CH), int(px // CW)
        g.ch[i, j] = IDX["·" if lum > 0.6 else "."]
        g.col[i, j] = np.array([150, 120, 160]) * lum * 0.55
    # bulles : montent, se balancent, grossissent un peu en approchant de la surface
    for x, y, laps, ph in BUBBLES:
        v = (y + laps * t / LOOP) % 1
        py = H * (1.05 - 1.1 * v)
        px = x + 14 * np.sin(TAU * (5 * t / LOOP + ph))
        i, j = int(py // CH), int(px // CW)
        if 0 <= i < ROWS and 0 <= j < COLS:
            g.ch[i, j] = IDX["°" if v < 0.3 else "o" if v < 0.75 else "O"]
            g.col[i, j] = np.array([170, 215, 255]) * (0.55 + 0.4 * v)


SCHOOL = [   # longueur, hauteur, sens, tours par boucle, départ, profondeur, couleur, ondulation, graine
    Axolotl(360, 180, -1, 1, 0.30, 0.2, "lilas", 30, 0.1),
    Axolotl(400, 1010, 1, 1, 0.80, 0.3, "rose", 35, 0.4),
    Axolotl(560, 330, 1, 1, 0.05, 0.55, "peche", 45, 0.7),
    Axolotl(520, 900, -1, 1, 0.55, 0.6, "lilas", 40, 0.85),
    Axolotl(900, 640, -1, 1, 0.42, 1.0, "rose", 60, 0.25),
]


def render(t):
    g = Grid()
    decor(g, t)
    for ax in SCHOOL:                          # du plus loin au plus proche
        draw_axolotl(g, ax, t)
    img = g.image()
    # lueur : deux flous ajoutés à l'image (calculés en petit, pour aller vite)
    base = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    small = base.resize((W // 4, H // 4), Image.BILINEAR)
    glow = 0.0
    for radius, gain in ((1.2, 1.0), (5, 0.7)):
        bl = small.filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BILINEAR)
        glow = glow + gain * np.asarray(bl, np.float32) / 255
    return (np.clip(img + glow, 0, 1) * 255).astype(np.uint8)


def cells(t):
    g = Grid()
    decor(g, t)
    for ax in SCHOOL:
        draw_axolotl(g, ax, t)
    return g.ch


def check():
    """la boucle est exacte : même image à t et t + LOOP, aux arrondis près
    (quelques cases sur 17 000 peuvent basculer ; d'une image à la suivante, des centaines changent)"""
    for t in (0.0, 3.3, 17.2, 29.9):
        same = (cells(t) == cells(t + LOOP)).mean()
        step = (cells(t) == cells(t + 1 / FPS)).mean()
        assert 1 - same < 0.004 and 1 - same < (1 - step) / 5, f"boucle inexacte à t={t}"
    print("boucle exacte")


def main():
    if sys.argv[1] == "--test":
        out = Path(sys.argv[2])
        for t in (0.0, 7.0, 14.0, 21.0, 28.0, 35.0):
            Image.fromarray(render(t)).save(out / f"t{t:04.1f}.png")
        return
    check()
    mp4, png = sys.argv[1:3]
    count = round(LOOP * FPS)
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
         "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-tune", "fastdecode", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    n = max(1, min(8, (os.cpu_count() or 2) - 2))
    with get_context("fork").Pool(n) as pool:
        for k, img in enumerate(pool.imap(render, [k / FPS for k in range(count)], chunksize=4)):
            if k == int(STILL * FPS):
                Image.fromarray(img).save(png)
            enc.stdin.write(img.tobytes())
            if k % 90 == 0:
                print(f"  {k}/{count}", flush=True)
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg a échoué")


if __name__ == "__main__":
    main()
