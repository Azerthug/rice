#!/usr/bin/env bash
# Réserve le bouton d'alimentation à Hyprland : sans ça, le système éteint le PC dès l'appui.
# S'arrête avec Hyprland, donc GDM et GNOME gardent leur comportement normal.

exec 9>"${XDG_RUNTIME_DIR:-/tmp}/rice-power-key.lock"
flock -n 9 || exit 0

pid="$(pgrep -u "$UID" -xo 'Hyprland|\.Hyprland-wrapp')" || exit 1
exec systemd-inhibit --what=handle-power-key --mode=block --who=Hyprland \
    --why="Bouton d'alimentation géré par le rice" tail -s 2 --pid="$pid" -f /dev/null
