"""Renders SKIPPED A BEAT (JIN2, @jin_22ee) as a looping video, for a wallpaper.

    render.py WORK_FOLDER OUTPUT.mp4 OUTPUT.png

Uses the artist's code and images as they are (downloaded by build.sh), bigger and with no
text on screen (the artist's credit is in the README). After the letters arrive, the work
repeats identically every 48 frames (one beat, 1.6 s): we keep the next 9 beats, and the
trail of the last frame leads exactly into the first one.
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
BEAT = 48                                  # frames per beat (1.6 s at 30 fps)

spec = importlib.util.spec_from_file_location("skipped", Path(sys.argv[1]) / "skipped_a_beat.py")
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

# Bigger letters: 120 x 68 cells of 11 x 17 px, i.e. 1320 x 1156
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
for i in range(first):                     # letters arriving: only for the trail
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
        same_phase = canvas.trail.copy()   # same moment of the beat, one beat later
    if i == first + BEAT + 3:              # still image: the heart mid-beat
        pygame.image.save(pygame.surfarray.make_surface(frame.transpose(1, 0, 2)), sys.argv[3])
    ff.stdin.write(frame.tobytes())
ff.stdin.close()
if ff.wait():
    sys.exit("ffmpeg failed")

# Seam: the trail after the last frame must be the one before the first frame
# (the letters flicker randomly: compare with the normal gap from one beat to the next)
seam = float(np.abs(canvas.trail - before).mean())
normal = float(np.abs(same_phase - before).mean())
print(f"loop seam: gap {seam:.4f}, between two beats: {normal:.4f}")
