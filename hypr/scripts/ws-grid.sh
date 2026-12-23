#!/usr/bin/env bash
# Moving around the 3x3 grid of workspaces.
#
#   1 2 3         right = +1     left = -1
#   4 5 6         up    = -3     down = +3
#   7 8 9
#
# Usage: ws-grid.sh go|move left|right|up|down
#   go   : go to the neighbouring workspace
#   move : send the active window to the neighbouring workspace and follow it
#
# It stops at the edges (no wrapping: 9 + 1 does nothing).

mode="${1:-}"
dir="${2:-}"

case "$dir" in
    right) delta=1 ;;
    left)  delta=-1 ;;
    up)    delta=-3 ;;
    down)  delta=3 ;;
    *) echo "Usage: $0 go|move left|right|up|down" >&2; exit 1 ;;
esac

cur="$(hyprctl activeworkspace -j | jq -r '.id')"
case "$cur" in
    ''|null|*[!0-9]*) cur=1 ;;   # special or unknown workspace: start again from 1
esac

new=$(( cur + delta ))
if [ "$new" -lt 1 ] || [ "$new" -gt 9 ]; then
    exit 0
fi

goto() {
    hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $1 }))" >/dev/null 2>&1 \
        || hyprctl dispatch workspace "$1" >/dev/null 2>&1
}

moveto() {
    hyprctl eval "hl.dispatch(hl.dsp.window.move({ workspace = $1 }))" >/dev/null 2>&1 \
        || hyprctl dispatch movetoworkspacesilent "$1" >/dev/null 2>&1
}

case "$mode" in
    go)   goto "$new" ;;
    move) moveto "$new"; goto "$new" ;;
    *) echo "Usage: $0 go|move left|right|up|down" >&2; exit 1 ;;
esac
