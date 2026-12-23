#!/usr/bin/env bash
# Creates the rice's static wallpapers in ~/Pictures/Wallpapers/static.
# Needs: python, ttf-jetbrains-mono-nerd.   Just one: build.sh moon
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pillow
nice "$TMP/venv/bin/python" -I "$HERE/make.py" "$HOME/Pictures/Wallpapers/static" "$@"
