#!/usr/bin/env bash
# Compile la transition « bulle » si besoin, puis affiche le chemin du programme.
# Nécessite : gcc, wayland, wayland-protocols, mesa.
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
OUT="$HOME/.local/state/rice/bin"
BIN="$OUT/bulle"
LAYER="$HERE/wlr-layer-shell-unstable-v1.xml"

if [ "$BIN" -nt "$HERE/bulle.c" ] && [ "$BIN" -nt "$LAYER" ]; then
    echo "$BIN"
    exit 0
fi

P=/usr/share/wayland-protocols
B="$(mktemp -d)"
trap 'rm -rf "$B"' EXIT
for xml in "$LAYER" "$P/stable/viewporter/viewporter.xml" "$P/stable/xdg-shell/xdg-shell.xml"; do
    n="$(basename "$xml" .xml)"
    wayland-scanner client-header "$xml" "$B/$n-client-protocol.h"
    wayland-scanner private-code "$xml" "$B/$n-protocol.c"
done
mkdir -p "$OUT"
# shellcheck disable=SC2046
cc -O2 -Wall -o "$BIN.tmp" -I"$B" "$HERE/bulle.c" "$B"/*-protocol.c \
    $(pkg-config --cflags --libs wayland-client wayland-egl egl glesv2) -lm >&2
mv "$BIN.tmp" "$BIN"
echo "$BIN"
