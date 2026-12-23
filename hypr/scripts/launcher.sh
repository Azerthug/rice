#!/usr/bin/env bash
# App launcher (SUPER + Space, and the "Apps" button of tablet mode).
# Laptop: rofi. Tablet: fuzzel at the top of the screen, shorter and with bigger rows for the
# fingers, so the on-screen keyboard (at the bottom) stays visible and usable; it opens too.
#   launcher.sh [TEXT]     TEXT: search already typed (typing on an empty workspace, see hypr/typeahead)
THEME="$HOME/.config/rofi/launcher.rasi"
pkill -x rofi && exit 0                      # a second press closes it

if [ -e "${XDG_RUNTIME_DIR:-/tmp}/rice-tablet" ]; then
    # fuzzel, not rofi: rofi's invisible area covers the whole screen, keyboard included,
    # and a tap on a key would close it; fuzzel's window is only as big as its list
    pkill -x fuzzel && exit 0
    ( sleep 0.4; "$(dirname "$(readlink -f "$0")")/osk.sh" show ) &   # once open: squeekboard hides on focus changes
    exec fuzzel --anchor=top --y-margin=8 --lines=5 --line-height=48 --width=36 \
                --icon-theme=Rice-apps --layer=overlay
fi
exec rofi -show drun -theme "$THEME" ${1:+-filter "$1"}
