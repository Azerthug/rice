"""Renders GOLDFISH (JIN2, @jin_22ee) in 1920x1200: video loop + still image.

usage: render.py goldfish.py OUTPUT.mp4 OUTPUT.png
       render.py goldfish.py --test FOLDER     (just a few frames)
"""
import importlib.util
import multiprocessing
import os
import subprocess
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"            # one core per process

import numpy as np
import pygame

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf"
FPS = 30
LOOP = 21.0                          # loop length; a multiple of 3 (letter cycle)
STILL = 9.0                          # time of the still image (seconds)

spec = importlib.util.spec_from_file_location("goldfish", sys.argv[1])
gf = importlib.util.module_from_spec(spec)
sys.modules["goldfish"] = gf         # so that multiprocessing finds gf.render
spec.loader.exec_module(gf)

# Full 16:10 screen, letters enlarged in the same proportion as the original
gf.W, gf.H = 1920, 1200
gf.CW, gf.CH, gf.FONT_PX = 9, 15, 15
gf.COLS, gf.ROWS = gf.W // gf.CW, gf.H // gf.CH
gf.ASPECT = (gf.COLS * gf.CW) / (gf.ROWS * gf.CH)


# ── Perfect loop ─────────────────────────────────
# The original starts over from zero at the end. Here each path is extended until it leaves
# the screen on both sides, and the laps overlap: while a fish finishes the previous lap,
# the next one starts its own. So the frame at t and at t + LOOP is the same.
EXTRA = [                            # (before, after): keys (t, x, y, z) added to each fish
    ([(-3.0, -4.2, -0.6, 0.2)], [(27.0, -4.8, 0.3, -0.6)]),
    ([(-7.0, 5.3, 1.0, -1.8)], [(27.0, -5.3, 1.0, -1.8)]),
    ([(-3.5, 4.4, -0.9, -0.4)], [(24.0, 4.4, -0.5, -0.3)]),
    ([(-6.0, -5.6, -0.5, -2.2)], [(25.0, 5.7, -0.3, -2.0)]),
    ([(-6.5, 5.3, 0.05, -1.6)], [(23.5, -5.4, 0.2, -1.9)]),
    ([(-2.5, -4.0, 0.6, 0.4)], [(23.5, -4.2, -0.4, 0.6)]),
]
U0, U1 = -8.0, 30.0                  # everything is off screen before U0 and after U1
gf.FISH = [(size, a + keys + b, yaw) for (size, keys, yaw), (a, b) in zip(gf.FISH, EXTRA)]
gf._T = np.linspace(U0, U1, 7601)    # same time step as the original
gf.PATHS = [gf._path(i) for i in range(len(gf.FISH))]

one_scene, one_bubbles, one_starbursts = gf.scene, gf.bubbles, gf.starbursts
gf.bubbles = lambda u: one_bubbles(u)[len(gf.BUB):]          # only the fish's ones


def water(t):
    """background bubbles: a whole number of rises per loop, which start and end off screen"""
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
gf.TRAIL **= 30 / FPS                # same trail whatever the frame rate


def compose(art):
    """same glow as the original, without the texts"""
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
    """checks that the loop is exact and that the paths end off screen"""
    for t in (0.013, 1.37, 5.01, 12.7, 20.9):
        for a, b in zip(sorted_points(t), sorted_points(t + LOOP)):
            assert np.allclose(a, b, atol=1e-6), f"inexact loop at t={t}"
    for i, (size, keys, _) in enumerate(gf.FISH):
        for u in (keys[0][0], keys[-1][0]):
            pos, push, tail, *_ = gf.where(i, u)
            P = gf.placed(i, u, gf.fish(u, tail, push, 0, size, 0)[0])[0]
            x, _, z, _ = gf.look(P)
            sx = x / np.maximum(z, 0.2) * gf.F * 0.5
            assert (np.abs(sx) > 0.5).all(), f"fish {i} visible at u={u}: {sx.min():.2f}..{sx.max():.2f}"
    print("exact loop")


def sorted_points(t):
    """scene at time t, independent of the lap number"""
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
    warm = 15                        # frames played before the first one, to build up the trails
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
            sys.exit("ffmpeg failed")


if __name__ == "__main__":
    main()
