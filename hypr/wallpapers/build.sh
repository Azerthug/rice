#!/usr/bin/env bash
# Crée les fonds d'écran statiques du rice dans ~/Pictures/Wallpapers/static.
# Nécessite : python, ttf-jetbrains-mono-nerd.   Un seul : build.sh lune
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pillow
nice "$TMP/venv/bin/python" -I "$HERE/make.py" "$HOME/Pictures/Wallpapers/static" "$@"
