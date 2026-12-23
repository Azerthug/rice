#!/usr/bin/env bash
# Turns the automatic rotation lock on / off.
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

LOCK="${XDG_RUNTIME_DIR:-/tmp}/rotate.lock"

if [ -e "$LOCK" ]; then
    rm -f "$LOCK"
    notify-send -t 2000 "$(t "Rotation")" "$(t "Automatic")"
    "$(dirname "$(readlink -f "$0")")/tablet.sh" rotate
else
    touch "$LOCK"
    notify-send -t 2000 "$(t "Rotation")" "$(t "Locked")"
fi
