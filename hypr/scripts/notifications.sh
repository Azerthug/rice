#!/usr/bin/env bash
# Notifications: "do not disturb" and the bell in the bar.
#   notifications.sh dnd       turns "do not disturb" on / off (urgent warnings still show)
#   notifications.sh status    JSON line for Waybar (module custom/notifications)
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

dnd_on() { makoctl mode 2>/dev/null | grep -qx do-not-disturb; }

case "${1:-status}" in
    dnd)
        makoctl mode -t do-not-disturb >/dev/null
        pkill -RTMIN+9 waybar 2>/dev/null
        dnd_on || notify-send -u low -t 2000 "$(t "Notifications")" "$(t "Do not disturb is off")" ;;
    status)
        count=$(makoctl history -j 2>/dev/null | jq length 2>/dev/null || echo 0)
        if dnd_on; then
            jq -cn --arg tip "$(t "Do not disturb") · $(t "click: history · right click: turn off")" \
                '{text: "󰂛", tooltip: $tip, class: "dnd"}'
        else
            jq -cn --arg tip "$count $(t "recent notifications") · $(t "right click: do not disturb")" \
                '{text: "󰂚", tooltip: $tip, class: "normal"}'
        fi ;;
    *) echo "Usage: $0 dnd | status" >&2; exit 1 ;;
esac
