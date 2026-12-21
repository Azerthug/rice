#!/usr/bin/env bash
# Active / désactive le verrou de rotation automatique.

LOCK="${XDG_RUNTIME_DIR:-/tmp}/rotate.lock"

if [ -e "$LOCK" ]; then
    rm -f "$LOCK"
    notify-send -t 2000 "Rotation" "Automatique"
    "$(dirname "$(readlink -f "$0")")/tablet.sh" rotate
else
    touch "$LOCK"
    notify-send -t 2000 "Rotation" "Verrouillée"
fi
