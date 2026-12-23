#!/usr/bin/env bash
# Locks the screen. In tablet mode, also shows the on-screen keyboard for the password.

pidof hyprlock >/dev/null && exit 0
HERE="$(dirname "$(readlink -f "$0")")"

if [ -e "${XDG_RUNTIME_DIR:-/tmp}/rice-tablet" ]; then
    "$HERE/osk.sh" show &
    hyprlock
    "$HERE/osk.sh" hide
else
    exec hyprlock
fi
