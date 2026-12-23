#!/usr/bin/env bash
# Generates the AXOLOTLS animated wallpaper (an original creation of the rice) in ~/Pictures/Wallpapers.
# Needs: python, ffmpeg, ttf-jetbrains-mono-nerd.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HOME/Pictures/Wallpapers"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/static" "$OUT/animated"

echo "→ Temporary Python environment"
python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pillow

echo "→ Rendering (a few minutes)"
nice "$TMP/venv/bin/python" -I "$HERE/render.py" "$TMP/axolotls.mp4" "$TMP/axolotls.png"
mv "$TMP/axolotls.png" "$OUT/static/"
mv "$TMP/axolotls.mp4" "$OUT/animated/"
echo "Done: $OUT"
