#!/usr/bin/env bash
# Generates the GOLDFISH wallpaper (a work by JIN2, @jin_22ee) in ~/Pictures/Wallpapers.
# Its licence forbids redistributing the work: the code is downloaded from the artist,
# and neither it nor the render is in this repo.
# Needs: python, ffmpeg, curl, ttf-jetbrains-mono-nerd.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HOME/Pictures/Wallpapers"
COMMIT="2c136eacda65f4dca7b9028208a59f864cda0597"
SUM="91ca64f16c5d704917416a8c219cead675f80266db5021f10e7170c50f38a254"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/static" "$OUT/animated" "$TMP/src"

echo "→ Downloading the work"
curl -fsS -o "$TMP/src/goldfish.py" \
    "https://raw.githubusercontent.com/JIN2-ASCII/-JIN2-ASCII/$COMMIT/GOLDFISH/goldfish.py"
echo "$SUM  $TMP/src/goldfish.py" | sha256sum -c --quiet

echo "→ Temporary Python environment"
python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pygame-ce

echo "→ Rendering (a few minutes)"
nice "$TMP/venv/bin/python" -I "$HERE/render.py" "$TMP/src/goldfish.py" "$TMP/goldfish.mp4" "$TMP/goldfish.png"
mv "$TMP/goldfish.png" "$OUT/static/"
mv "$TMP/goldfish.mp4" "$OUT/animated/"
echo "Done: $OUT"
