"""Rend GOLDFISH (JIN2, @jin_22ee) en 1920x1200 : boucle vidéo + image fixe.

usage : render.py goldfish.py SORTIE.mp4 SORTIE.png
        render.py goldfish.py --test DOSSIER     (quelques images seulement)
"""
import importlib.util
import multiprocessing
import os
import subprocess
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"            # un cœur par processus

import numpy as np
import pygame

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf"
FPS = 30
LOOP = 21.0                          # durée de la boucle ; multiple de 3 (cycle des lettres)
STILL = 9.0                          # instant de l'image fixe (secondes)

spec = importlib.util.spec_from_file_location("goldfish", sys.argv[1])
gf = importlib.util.module_from_spec(spec)
sys.modules["goldfish"] = gf         # pour que multiprocessing retrouve gf.render
spec.loader.exec_module(gf)

# Plein écran 16:10, lettres agrandies dans la même proportion que l'original
gf.W, gf.H = 1920, 1200
gf.CW, gf.CH, gf.FONT_PX = 9, 15, 15
gf.COLS, gf.ROWS = gf.W // gf.CW, gf.H // gf.CH
gf.ASPECT = (gf.COLS * gf.CW) / (gf.ROWS * gf.CH)


# ── Boucle parfaite ──────────────────────────────
# L'original repart de zéro à la fin. Ici chaque trajet est prolongé jusqu'à sortir de
# l'écran des deux côtés, et on superpose les tours : pendant qu'un poisson finit le tour
# précédent, le suivant commence le sien. L'image à t et à t + LOOP est donc la même.
EXTRA = [                            # (avant, après) : clés (t, x, y, z) ajoutées à chaque poisson
    ([(-3.0, -4.2, -0.6, 0.2)], [(27.0, -4.8, 0.3, -0.6)]),
    ([(-7.0, 5.3, 1.0, -1.8)], [(27.0, -5.3, 1.0, -1.8)]),
    ([(-3.5, 4.4, -0.9, -0.4)], [(24.0, 4.4, -0.5, -0.3)]),
    ([(-6.0, -5.6, -0.5, -2.2)], [(25.0, 5.7, -0.3, -2.0)]),
    ([(-6.5, 5.3, 0.05, -1.6)], [(23.5, -5.4, 0.2, -1.9)]),
    ([(-2.5, -4.0, 0.6, 0.4)], [(23.5, -4.2, -0.4, 0.6)]),
]
U0, U1 = -8.0, 30.0                  # tout est hors champ avant U0 et après U1
gf.FISH = [(size, a + keys + b, yaw) for (size, keys, yaw), (a, b) in zip(gf.FISH, EXTRA)]
gf._T = np.linspace(U0, U1, 7601)    # même pas de temps que l'original
gf.PATHS = [gf._path(i) for i in range(len(gf.FISH))]

one_scene, one_bubbles, one_starbursts = gf.scene, gf.bubbles, gf.starbursts
gf.bubbles = lambda u: one_bubbles(u)[len(gf.BUB):]          # seulement celles des poissons


def water(t):
    """bulles du décor : un nombre entier de montées par boucle, qui commencent et finissent hors champ"""
    out = []
    for j, (bx, by, bz, speed, _) in enumerate(gf.BUB):
        z = -1.0 + bz * 1.8
        half = 2 * (4.2 - z) / (gf.F * gf.ASPECT) + 0.15
        turns = 1 + round(speed)
        y = 0.05 + (((by + turns * t / LOOP) % 1) * 2 - 1) * half
        sway = 0.05 * np.sin(2 * np.pi * 7 * t / LOOP + j)
        out.append(((bx - 0.5) * 5.0 + sway, y, z))
    return np.array(out)


def scene(t):
    parts = []
    for turn in range(-2, 3):
        u = t + turn * LOOP
        if U0 <= u <= U1:
            P, shade, tag, part, info = one_scene(u)
            parts.append((P, shade, tag, np.where(part >= 0, part + 1000 * (turn + 2), part)))
    b = water(t)
    parts.append((b, np.full(len(b), 0.8), np.full(len(b), gf.BUBBLE), -np.ones(len(b), int)))
    return (*(np.concatenate(c) for c in zip(*parts)), info)


PULSE = round(7 * LOOP / (2 * np.pi)) * 2 * np.pi / (7 * LOOP)
gf.scene = scene
gf.starbursts = lambda g, t, *a, **k: one_starbursts(g, t * PULSE, *a, **k)
gf.TRAIL **= 30 / FPS                # même traînée quelle que soit la cadence


def compose(art):
    """même lueur que l'original, sans les textes"""
    s = art.copy()
    s.blit(gf.glow_layer(gf.blur(art, 4, 5), 0.75 * gf.GLOW), (0, 0), special_flags=pygame.BLEND_ADD)
    s.blit(gf.glow_layer(gf.blur(art, 8, 22), 0.45 * gf.GLOW), (0, 0), special_flags=pygame.BLEND_ADD)
    return pygame.surfarray.array3d(s).transpose(1, 0, 2)


def save(img, path):
    pygame.image.save(pygame.surfarray.make_surface(img.transpose(1, 0, 2)), str(path))


def frames(pool, times):
    canvas = gf.Canvas(gf.glyphs())
    canvas.reset()
    for res in pool.imap(gf.render, times, chunksize=2):
        yield compose(canvas.draw(res)[0])


def check():
    """vérifie que la boucle est exacte et que les trajets finissent hors champ"""
    for t in (0.013, 1.37, 5.01, 12.7, 20.9):
        for a, b in zip(sorted_points(t), sorted_points(t + LOOP)):
            assert np.allclose(a, b, atol=1e-6), f"boucle inexacte à t={t}"
    for i, (size, keys, _) in enumerate(gf.FISH):
        for u in (keys[0][0], keys[-1][0]):
            pos, push, tail, *_ = gf.where(i, u)
            P = gf.placed(i, u, gf.fish(u, tail, push, 0, size, 0)[0])[0]
            x, _, z, _ = gf.look(P)
            sx = x / np.maximum(z, 0.2) * gf.F * 0.5
            assert (np.abs(sx) > 0.5).all(), f"poisson {i} visible à u={u} : {sx.min():.2f}..{sx.max():.2f}"
    print("boucle exacte")


def sorted_points(t):
    """scène à l'instant t, sans dépendre du numéro de tour"""
    P, shade, tag, part, _ = gf.scene(t)
    P = np.c_[P, shade, tag, np.where(part >= 0, part % 1000, -1)]
    sx = gf.look(P[:, :3])
    seen = np.abs(sx[0] / np.maximum(sx[2], 0.2) * gf.F * 0.5) < 0.5
    seen &= np.abs(sx[1] / np.maximum(sx[2], 0.2) * gf.F * 0.5 * gf.ASPECT) < 0.5
    P = np.round(P[seen], 7)
    return [P[np.lexsort(P.T)]]


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    pygame.font.SysFont = lambda _names, size: pygame.font.Font(FONT, size)
    n = max(1, min(8, (os.cpu_count() or 2) - 2))
    count = round(LOOP * FPS)
    warm = 15                        # images jouées avant la première, pour installer les traînées
    check()
    with multiprocessing.get_context("fork").Pool(n) as pool:
        if sys.argv[2] == "--test":
            for at in (0.0, 1.5, 3.0, 4.5, 6.0, 9.0, 12.0, 15.0, 18.0):
                *_, img = frames(pool, [(at + k / FPS) % LOOP for k in range(-5, 1)])
                save(img, Path(sys.argv[3]) / f"t{at:04.1f}.png")
            return
        mp4, png = sys.argv[2:4]
        enc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{gf.W}x{gf.H}",
             "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
             "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-tune", "fastdecode", "-pix_fmt", "yuv420p",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
        times = [(k % count) / FPS for k in range(-warm, count)]
        for k, img in enumerate(frames(pool, times), -warm):
            if k == int(STILL * FPS):
                save(img, png)
            if k >= 0:
                enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():
            sys.exit("ffmpeg a échoué")


if __name__ == "__main__":
    main()
