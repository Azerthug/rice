"""Rendu de SKIPPED A BEAT (JIN2, @jin_22ee) en vidéo qui boucle, pour fond d'écran.

    render.py DOSSIER_DE_L_OEUVRE SORTIE.mp4 SORTIE.png

Utilise le code et les images de l'artiste tels quels (téléchargés par build.sh), en plus
grand et sans texte à l'écran (le crédit de l'artiste est dans le README). Après l'arrivée des lettres, l'œuvre se répète à
l'identique toutes les 48 images (un battement, 1,6 s) : on garde les 9 battements suivants,
et la traînée de la dernière image mène exactement à la première.
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
import numpy as np
import pygame

SW, SH = 1920, 1200
BEAT = 48                                  # images par battement (1,6 s à 30 i/s)

spec = importlib.util.spec_from_file_location("skipped", Path(sys.argv[1]) / "skipped_a_beat.py")
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

# Lettres plus grandes : 120 x 68 cellules de 11 x 17 px, soit 1320 x 1156
k = 11 / art.CW
art.CW, art.CH, art.FONT_PX = 11, 17, 18
art.W, art.H = art.COLS * art.CW, art.ROWS * art.CH
art.SPLIT = round(art.SPLIT * k)
art.MONO = "notosansmono,jetbrainsmononerdfontmono,dejavusansmono,monospace"
X, Y = (SW - art.W) // 2, (SH - art.H) // 2

pygame.init()
canvas = art.Canvas(art.glyphs())


def compose(img):
    a = art.to_surface(img)
    s = pygame.Surface((SW, SH))
    s.blit(a, (X, Y))
    for kk, r, amount in ((4, 6, 0.75), (8, 27, 0.45)):
        glow = art.glow_layer(art.blur(a, kk, r), amount)
        s.blit(glow, (X, Y), special_flags=pygame.BLEND_ADD)
    return pygame.surfarray.array3d(s).transpose(1, 0, 2).copy()


first = len(art.LETTERS) - (len(art.LETTERS) - BEAT) // BEAT * BEAT       # 48
for i in range(first):                     # arrivée des lettres : seulement pour la traînée
    canvas.draw(i)
before = canvas.trail.copy()

ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SW}x{SH}",
     "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
     "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-tune", "fastdecode", "-pix_fmt", "yuv420p",
     "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
for i in range(first, len(art.LETTERS)):
    frame = compose(canvas.draw(i))
    if i == first + BEAT - 1:
        same_phase = canvas.trail.copy()   # même moment du battement, un battement plus tard
    if i == first + BEAT + 3:              # image fixe : le cœur en plein battement
        pygame.image.save(pygame.surfarray.make_surface(frame.transpose(1, 0, 2)), sys.argv[3])
    ff.stdin.write(frame.tobytes())
ff.stdin.close()
if ff.wait():
    sys.exit("ffmpeg a échoué")

# Raccord : la traînée après la dernière image doit être celle d'avant la première
# (les lettres scintillent au hasard : on compare à l'écart normal d'un battement au suivant)
seam = float(np.abs(canvas.trail - before).mean())
normal = float(np.abs(same_phase - before).mean())
print(f"raccord de la boucle : écart {seam:.4f}, entre deux battements : {normal:.4f}")
