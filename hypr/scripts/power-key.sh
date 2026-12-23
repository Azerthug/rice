#!/usr/bin/env bash
# Reserves the power button for Hyprland: without this, the system shuts the PC down on press.
# Stops with Hyprland, so GDM and GNOME keep their normal behavior.

exec 9>"${XDG_RUNTIME_DIR:-/tmp}/rice-power-key.lock"
flock -n 9 || exit 0

pid="$(pgrep -u "$UID" -xo 'Hyprland|\.Hyprland-wrapp')" || exit 1
exec systemd-inhibit --what=handle-power-key --mode=block --who=Hyprland \
    --why="Power button handled by the rice" tail -s 2 --pid="$pid" -f /dev/null
