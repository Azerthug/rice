"""Crée les fonds d'écran statiques du rice, en 1920x1200 : make.py DOSSIER [nom…]"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1200
CW, CH = 9, 15                                   # cellule d'une lettre, comme GOLDFISH
FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf"
RAMP = " .,:;+=xoa#&%$@"


# ── Outils ───────────────────────────────────────
def hexa(*codes):
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in codes], float)


def gradient(colors, v):
    """couleur le long d'une palette, v entre 0 et 1"""
    v = np.clip(v, 0, 1) * (len(colors) - 1)
    i = np.minimum(v.astype(int), len(colors) - 2)
    f = (v - i)[..., None]
    return colors[i] * (1 - f) + colors[i + 1] * f


def noise(h, w, beta, seed, low=1.0):
    """bruit doux (spectre en 1/f^beta), entre -1 et 1"""
    rng = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(h)[:, None] * h, np.fft.rfftfreq(w)[None] * w * h / w)
    amp = np.where(f < low, 0, 1 / np.maximum(f, 1) ** beta)
    n = np.fft.irfft2(amp * np.exp(2j * np.pi * rng.random(f.shape)), (h, w))
    return n / np.abs(n).max()


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def finish(img, seed=0, grain=1.6):
    """léger grain, pour éviter les bandes dans les dégradés"""
    img = img + np.random.default_rng(seed).normal(0, grain, img.shape[:2])[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def grid(sub=3):
    """centres des sous-points de chaque lettre, en pixels"""
    rows, cols = H // CH, W // CW
    y = (np.arange(rows * sub) + 0.5) * CH / sub
    x = (np.arange(cols * sub) + 0.5) * CW / sub
    return np.meshgrid(x, y)


def ascii_art(lum, color, back, glow=0.9, sub=3, seed=1):
    """dessine une image en lettres, avec une lueur"""
    rows, cols = H // CH, W // CW
    mean = lambda a: a.reshape(rows, sub, cols, sub, -1).mean((1, 3))
    lum, color = np.clip(mean(lum)[..., 0], 0, 1), mean(color)
    font = ImageFont.truetype(FONT, 15)
    tiles = []
    for ch in RAMP:
        t = Image.new("L", (CW, CH))
        ImageDraw.Draw(t).text((0, -3), ch, font=font, fill=255)
        tiles.append(np.asarray(t, float) / 255)
    jitter = np.random.default_rng(seed).uniform(-0.6, 0.6, lum.shape)
    idx = np.clip(np.round(lum ** 0.8 * (len(RAMP) - 1) + jitter * (lum > 0.04)), 0, len(RAMP) - 1).astype(int)
    idx[lum < 0.02] = 0
    mask = np.array(tiles)[idx].transpose(0, 2, 1, 3).reshape(rows * CH, cols * CW)
    ink = np.repeat(np.repeat(color * (0.35 + 0.65 * lum[..., None]), CH, 0), CW, 1) * mask[..., None]
    ink = np.pad(ink, ((0, H - rows * CH), (0, W - cols * CW), (0, 0)))      # 1920 n'est pas un multiple de 9
    layer = Image.fromarray(np.clip(ink, 0, 255).astype(np.uint8))
    out = back + ink
    for radius, k in ((4, 0.7), (22, 0.9)):
        out = out + np.asarray(layer.filter(ImageFilter.GaussianBlur(radius)), float) * k * glow
    return out


# ── Pour tes goûts ──────────────────────
def meduses():
    """méduses en ASCII, aux couleurs Bubblegum"""
    X, Y = grid()
    lum = np.zeros_like(X)
    tint = np.zeros_like(X)
    rng = np.random.default_rng(8)
    for cx, cy, r, power, lean in ((1180, 400, 270, 1.0, 0.10), (500, 300, 125, 0.6, -0.12), (330, 830, 80, 0.4, 0.15)):
        u, v = (X - cx) / r, (Y - cy) / r
        u = u + lean * v
        bell = np.clip(1 - u ** 2 - (np.minimum(v, 0) / 0.82) ** 2, 0, 1)
        skirt = 0.16 + 0.05 * np.cos(u * 22)
        inside = (v < skirt) & (u ** 2 + (np.minimum(v, 0) / 0.82) ** 2 < 1)
        ribs = 0.5 + 0.5 * np.cos(np.arcsin(np.clip(u / np.sqrt(np.clip(1 - (np.minimum(v, 0) / 0.82) ** 2, 0.02, 1)), -1, 1)) * 15)
        shade = 0.22 + 0.62 * (1 - np.sqrt(bell)) ** 1.6 + 0.2 * ribs * (1 - bell) + 0.4 * np.exp(-((u + 0.35) ** 2 + (v + 0.45) ** 2) / 0.05)
        shade += 0.55 * np.exp(-((u / 0.34) ** 2 + ((v + 0.12) / 0.2) ** 2))
        shade += 0.35 * np.exp(-((v - skirt + 0.05) / 0.045) ** 2)
        new = np.where(inside, shade, 0) * power
        t = np.where(inside, 0.25 + 0.5 * (v + 0.8), 0)
        for k in range(17):                      # filaments
            x0 = -0.9 + 1.8 * k / 16
            length = rng.uniform(1.5, 2.9)
            s = np.clip((v - 0.1) / length, 0, 1)
            path = x0 * (1 - 0.35 * s) + 0.13 * np.sin(v * rng.uniform(2.2, 3.6) + rng.uniform(0, 6)) * (0.2 + s)
            line = np.exp(-((u - path) / (0.020 + 4 / r * 0.5)) ** 2) * (v > 0.1) * (v < 0.1 + length) * (1 - s) ** 0.8
            new = np.maximum(new, 0.62 * line * power)
            t = np.where(line > 0.2, 0.6 + 0.4 * s, t)
        for k in range(4):                       # bras, plus épais et froissés
            length = rng.uniform(1.2, 1.9)
            s = np.clip((v - 0.05) / length, 0, 1)
            path = (-0.27 + 0.18 * k) * (1 + 0.4 * s) + 0.12 * np.sin(v * 3 + k * 1.4) * s
            width = (0.085 + 0.03 * np.sin(v * 19 + k)) * (1 - s * 0.75)
            arm = np.exp(-((u - path) / width) ** 2) * (v > 0.05) * (v < 0.05 + length) * (1 - s)
            new = np.maximum(new, 0.85 * arm * power)
            t = np.where(arm > 0.3, 0.15 + 0.5 * s, t)
        tint = np.where(new > lum, t, tint)
        lum = np.maximum(lum, new)
    specks = np.random.default_rng(3).random((H // CH, W // CW))
    specks = np.kron(np.where(specks > 0.994, (specks - 0.994) / 0.006 * 0.35 + 0.1, 0), np.ones((3, 3)))
    tint = np.where(specks > lum, 0.8, tint)
    lum = np.maximum(lum, specks)
    yy = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    back = gradient(hexa("171022", "120c1a", "0b0810"), yy)
    return finish(ascii_art(lum ** 0.75 * 1.12, gradient(hexa("fff0f6", "ffbddb", "ff9fd2", "d3bfff", "a09bff"), tint), back, 1.5))


def dunes():
    """collines douces au crépuscule, du rose au violet"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    img = gradient(hexa("2b1f4a", "6b4a8c", "c77fb5", "ffb3cf", "ffd9d0"), yy / (H * 0.68))
    d = np.hypot(xx - 1330, yy - 520)
    img += np.exp(-d / 230)[..., None] * hexa("ffd9c8")[0] * 0.38
    sun = smooth(121, 119, d)[..., None]
    img = img * (1 - sun) + sun * gradient(hexa("fff6ec", "ffc4d6"), (yy - 400) / 240)
    stars = np.random.default_rng(5).random((H, W))
    img += ((stars > 0.99985) * np.clip(1 - yy / 420, 0, 1))[..., None] * 150
    n = 8
    for k in range(n):
        f = k / (n - 1)
        rng = np.random.default_rng(40 + k)
        line = sum(np.sin(2 * np.pi * q * xx[0] / W * 0.8 + rng.uniform(0, 6.28)) / q ** 1.5 for q in range(1, 8))
        line = line / np.abs(line).max()
        top = H * (0.53 + 0.40 * f ** 1.05) + line * (40 + 62 * f)
        depth = yy - top[None]
        color = gradient(hexa("eea3c8", "b678bd", "73509c", "3d2c66", "191230"), np.full((H, W), f))
        color = color * (1.10 - 0.26 * smooth(0, 190, depth))[..., None] + (np.exp(-np.clip(depth, 0, None) / 7) * (1 - f) * 34)[..., None]
        a = smooth(-0.8, 0.8, depth)[..., None]
        img = img * (1 - a) + color * a
    return finish(img, 2, 2.2)


def lune():
    """lune ASCII au-dessus d'une mer calme"""
    X, Y = grid()
    cx, cy, r, sea = 1290, 400, 235, 790
    d = np.hypot(X - cx, Y - cy) / r
    z = np.sqrt(np.clip(1 - d ** 2, 0, 1))
    light = np.clip(((X - cx) * -0.50 + (Y - cy) * -0.36) / r + z * 0.80, 0, 1)
    seas = noise(*X.shape, 1.7, 12, low=5)
    rng = np.random.default_rng(21)
    craters = np.zeros_like(X)
    for _ in range(26):
        a, q, s = rng.uniform(0, 6.28), rng.uniform(0, 0.9) ** 0.5, rng.uniform(0.04, 0.13)
        e = np.hypot((X - cx) / r - q * np.cos(a), (Y - cy) / r - q * np.sin(a)) / s
        craters += 0.22 * np.exp(-((e - 1) / 0.22) ** 2) - 0.18 * (e < 0.9)
    moon = np.where(d < 1, np.clip(0.10 + light * (0.86 + 0.55 * seas) + craters * light, 0.05, 1), 0)
    under = Y > sea
    t = np.clip((Y - sea) / (H - sea), 0, 1)
    wave = np.sin(X / (24 + 90 * t) + 7 * noise(*X.shape, 1.5, 30, low=3) + Y * 0.21) * np.sin(Y / (5 + 15 * t) + X / 260)
    path = np.exp(-((X - cx) / (85 + 330 * t)) ** 2)
    water = np.where(under, np.clip(0.10 + 0.10 * wave + path * (0.36 + 0.62 * wave), 0, 1), 0)
    s = rng.random((H // CH, W // CW))
    stars = np.kron(np.where(s > 0.988, (s - 0.988) / 0.012 * 0.5 + 0.08, 0), np.ones((3, 3))) * (Y < sea - 20) * (d > 1.08)
    lum = np.maximum(np.maximum(moon, water), stars)
    tint = np.where(under, 0.30 + 0.62 * (1 - path) + 0.1 * t, np.where(d < 1, 0.55 * (1 - light), 0.7))
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    back = gradient(hexa("0a0a18", "141230", "241a3c", "0b0a1a", "070711"), yy / H)
    back += (np.exp(-np.hypot(xx - cx, yy - cy) / 260) * 42)[..., None] * hexa("cdb9f5")[0] / 255
    return finish(ascii_art(lum, gradient(hexa("fff4ea", "ffd0e2", "cdb9f5", "7f86d8"), tint), back, 0.7))


# ── Pour mon plaisir ─────────────────────────────
def attracteur():
    """attracteur de Peter de Jong : quatre nombres, deux sinus, et tout ça en sort"""
    a, b, c, d = 1.641, 1.902, 0.316, 1.525
    rng = np.random.default_rng(0)
    x, y = rng.uniform(-1, 1, (2, 400_000))
    s = 2                                        # suréchantillonnage
    w, h = W * s, H * s
    count, hue = np.zeros(w * h), np.zeros(w * h)
    for i in range(260):
        nx, ny = np.sin(a * y) - np.cos(b * x), np.sin(c * x) - np.cos(d * y)
        speed = np.hypot(nx - x, ny - y)
        x, y = nx, ny
        if i < 20:
            continue
        px, py = ((x / 4.2 + 0.5) * w).astype(int), ((y / 4.2 + 0.5) * h).astype(int)
        k = py * w + px
        count += np.bincount(k, minlength=w * h)
        hue += np.bincount(k, speed, minlength=w * h)
    pool = lambda v: v.reshape(h, w)[:, :].reshape(H, s, W, s).sum((1, 3))
    count, hue = pool(count), pool(hue)
    v = np.log1p(count) / np.log1p(np.percentile(count[count > 0], 99.7))
    color = gradient(hexa("5de0d0", "6f8cff", "b57bff", "ff7ac0", "ffc46b"), hue / np.maximum(count, 1) / 3.2)
    ink = color * np.clip(v, 0, 1.15)[..., None] ** 1.9
    glow = np.asarray(Image.fromarray(np.clip(ink, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16)), float)
    return finish(hexa("08080f")[0] + ink + glow * 0.55, 4, 1.2)


def relief():
    """carte d'une île qui n'existe pas, en courbes de niveau"""
    n = noise(H, W, 2.5, 77, low=1) + 0.25 * noise(H, W, 2.4, 78, low=4)
    v = (n - n.min()) / (n.max() - n.min())
    z = v * 34
    gy, gx = np.gradient(z)
    slope = np.hypot(gx, gy) + 1e-4
    dist = np.abs(z - np.round(z)) / slope          # distance à la courbe, en pixels
    major = np.round(z).astype(int) % 5 == 0
    line = np.where(major, smooth(1.9, 0.7, dist), 0.50 * smooth(1.3, 0.3, dist))
    shade = np.clip((-gx - gy) / 0.10, -1, 1) * 0.10
    base = gradient(hexa("0d1b2a", "12303a", "1c3f3f", "3a3148", "4a2b45"), v) * (0.72 + shade)[..., None]
    ink = gradient(hexa("4fb3bf", "7fe0c3", "ffe2a8", "ffab91", "ff8fb8"), v)
    return finish(base * (1 - line[..., None] * 0.85) + ink * line[..., None] * 0.85, 6, 1.4)


def penrose():
    """pavage de Penrose : il remplit le plan sans jamais se répéter"""
    phi = (1 + 5 ** 0.5) / 2
    s = 2
    center = complex(W * 0.36 * s, H * 0.56 * s)
    tris = []
    for i in range(10):
        b, c = (1750 * s * np.exp(1j * (2 * i + o) * np.pi / 10) for o in (-1, 1))
        tris.append((0, 0j, c, b) if i % 2 == 0 else (0, 0j, b, c))
    for _ in range(7):
        new = []
        for kind, a, b, c in tris:
            if kind == 0:
                p = a + (b - a) / phi
                new += [(0, c, p, b), (1, p, c, a)]
            else:
                q, r = b + (a - b) / phi, b + (c - b) / phi
                new += [(1, r, c, a), (1, q, r, b), (0, r, q, a)]
        tris = new
    im = Image.new("RGB", (W * s, H * s), "#120d18")
    draw = ImageDraw.Draw(im)
    warm, cool = hexa("ffd6a5", "ff9fb2", "d46a9f", "7a3b78", "2d1b3d"), hexa("bde0fe", "a3a8f0", "6f6ac0", "3c3a78", "1a1a38")
    edges = []
    for kind, a, b, c in tris:
        pts = [(z + center) for z in (a, b, c)]
        if max(p.real for p in pts) < 0 or min(p.real for p in pts) > W * s or max(p.imag for p in pts) < 0 or min(p.imag for p in pts) > H * s:
            continue
        mid = b + c
        far = abs(mid / 2) / (1500 * s)
        turn = np.angle(c - b if kind else b - c) * 5 / np.pi
        light = 0.90 + 0.13 * np.cos(round(turn) * 2 * np.pi / 5)
        color = gradient(warm if kind else cool, np.array(far ** 0.8 * 1.12)) * light
        xy = [(p.real, p.imag) for p in pts]
        draw.polygon(xy, fill=tuple(int(min(v, 255)) for v in color))
        edges.append((xy[2], xy[0], xy[1]))
    for e in edges:                              # la base du triangle est interne au losange
        draw.line(e, fill="#120d18", width=3 * s // 2 + 1, joint="curve")
    return finish(np.asarray(im.resize((W, H), Image.LANCZOS), float), 9, 1.2)


ART = {f.__name__: f for f in (meduses, dunes, lune, attracteur, relief, penrose)}


def save(job):
    out, name = job
    ART[name]().save(out / f"{name}.png", optimize=True)
    return name


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        for name in pool.map(save, [(out, n) for n in sys.argv[2:] or ART]):
            print("→", name)
