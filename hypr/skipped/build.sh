#!/usr/bin/env bash
# Generates the SKIPPED A BEAT animated wallpaper (a work by JIN2, @jin_22ee) in ~/Pictures/Wallpapers.
# Its licence forbids redistributing the work: it is downloaded from the artist,
# and neither it nor the render is in this repo.
# Needs: python, ffmpeg, curl, noto-fonts.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HOME/Pictures/Wallpapers"
COMMIT="390f09b86a1b230c6ea58140cc5406f5ac67adad"
URL="https://raw.githubusercontent.com/JIN2-ASCII/-JIN2-ASCII/$COMMIT/SKIPPED-A-BEAT"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/static" "$OUT/animated" "$TMP/src"

echo "→ Downloading the work"
for f in skipped_a_beat.py skipped_a_beat_frames.npz; do
    curl -fsS -o "$TMP/src/$f" "$URL/$f"
done
(cd "$TMP/src" && sha256sum -c --quiet) <<'SUMS'
4d2a2d16242ed82cc3eabe73592b44d761a6f178db7d53cdf5fb4630e693e6e4  skipped_a_beat.py
a26d37ef729f010b73f538721e23436c8e2f95e4a81dedbfc38e016ddb477a89  skipped_a_beat_frames.npz
SUMS

echo "→ Temporary Python environment"
python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pygame-ce

echo "→ Rendering (about a minute)"
nice "$TMP/venv/bin/python" -I "$HERE/render.py" "$TMP/src" "$TMP/skipped-a-beat.mp4" "$TMP/skipped-a-beat.png"
mv "$TMP/skipped-a-beat.png" "$OUT/static/"
mv "$TMP/skipped-a-beat.mp4" "$OUT/animated/"
# Length of one beat in the video: heartbeat.sh uses it to follow your pulse
echo 1.6 > "$OUT/animated/skipped-a-beat.beat"
# Calm variant: the same video (hard link, no extra space), at the original speed
ln -f "$OUT/animated/skipped-a-beat.mp4" "$OUT/animated/skipped-a-beat-calm.mp4"
echo 1 > "$OUT/animated/skipped-a-beat-calm.speed"
echo "Done: $OUT"
