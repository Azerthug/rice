#!/usr/bin/env bash
# Lid of the laptop: closing it locks the session and turns the screen off (no suspend);
# opening it turns the screen back on, on the lock screen.
#   lid.sh close | open          (called by hyprland.lua on the "Lid Switch" events)
# For the laptop not to suspend as well, logind must ignore the lid: see the README,
# "Closing the lid" (/etc/systemd/logind.conf.d/rice-lid.conf).
HERE="$(dirname "$(readlink -f "$0")")"
SCREEN=eDP-1                       # the built-in screen (hyprctl monitors)

case "${1:-}" in
    close)
        setsid -f "$HERE/lock.sh" >/dev/null 2>&1 </dev/null
        sleep 1                    # let hyprlock appear before the screen goes dark
        hyprctl dispatch "hl.dsp.dpms({ action = \"off\", monitor = \"$SCREEN\" })" >/dev/null ;;
    open)
        hyprctl dispatch "hl.dsp.dpms({ action = \"on\", monitor = \"$SCREEN\" })" >/dev/null ;;
    *)  echo "Usage: $0 close|open" >&2; exit 1 ;;
esac
