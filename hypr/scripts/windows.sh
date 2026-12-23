#!/usr/bin/env bash
# List of open windows; pick one to go to it.
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

list="$(hyprctl clients -j | jq -r 'map(select(.mapped and .workspace.id > 0)) | sort_by(.focusHistoryID)[]
    | "\(.address)\t\(.workspace.id)  \(.class | split(".") | last) — \(.title | gsub("[\\n\\t]"; " "))"')"
[ -n "$list" ] || { notify-send -t 1500 "$(t "Windows")" "$(t "No open windows")"; exit 0; }

i="$(cut -f2- <<<"$list" | fuzzel --dmenu --index --only-match --line-height=52 --width=48 --lines=8 --prompt "$(t "Windows")  ")"
[ -n "$i" ] && [ "$i" -ge 0 ] || exit 0
addr="$(sed -n "$((i + 1))p" <<<"$list" | cut -f1)"
hyprctl dispatch "hl.dsp.focus({ window = \"address:$addr\" })" >/dev/null
