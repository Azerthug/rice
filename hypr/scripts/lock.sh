#!/usr/bin/env bash
# Verrouille l'écran. En mode tablette, affiche aussi le clavier virtuel pour le mot de passe.

pidof hyprlock >/dev/null && exit 0
HERE="$(dirname "$(readlink -f "$0")")"

if [ -e "${XDG_RUNTIME_DIR:-/tmp}/rice-tablet" ]; then
    "$HERE/osk.sh" show &
    hyprlock
    "$HERE/osk.sh" hide
else
    exec hyprlock
fi
