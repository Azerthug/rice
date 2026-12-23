#!/usr/bin/env bash
# Battery warnings, since the bar is hidden most of the time (started by hyprland.lua).
#   • plugged in / unplugged: a short note with the percentage
#   • 15 %: "battery low"   • 5 %: an urgent warning that stays until you plug in
# Also applies the charge limit chosen in the quick panel (~/.config/rice/charge-limit).
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

BAT="$(ls -d /sys/class/power_supply/BAT* 2>/dev/null | head -1)"
AC="$(ls -d /sys/class/power_supply/AC* 2>/dev/null | head -1)"
[ -n "$BAT" ] || exit 0
LOW=15 CRITICAL=5

exec 9>"${XDG_RUNTIME_DIR:-/tmp}/rice-battery.lock"     # one instance at a time
flock -n 9 || exit 0

limit="$(cat "$HOME/.config/rice/charge-limit" 2>/dev/null)"
[ -n "$limit" ] && [ -w "$BAT/charge_control_end_threshold" ] && echo "$limit" > "$BAT/charge_control_end_threshold"

plugged() { [ "$(cat "$AC/online" 2>/dev/null)" = 1 ]; }
was_plugged=$(plugged && echo 1 || echo 0)
warned=100          # lowest level already warned about, so each warning comes once
urgent_id=""

while sleep 15; do
    pct=$(cat "$BAT/capacity" 2>/dev/null) || continue
    now=$(plugged && echo 1 || echo 0)
    if [ "$now" != "$was_plugged" ]; then
        was_plugged=$now
        if [ "$now" = 1 ]; then
            [ -n "$urgent_id" ] && makoctl dismiss -n "$urgent_id" 2>/dev/null
            urgent_id="" warned=100
            notify-send -u low -t 2500 -i battery-good-charging "$(t "Charging")" "$pct %"
        else
            notify-send -u low -t 2500 -i battery-good "$(t "On battery")" "$pct %"
        fi
    fi
    [ "$now" = 1 ] && continue
    if [ "$pct" -le "$CRITICAL" ] && [ "$warned" -gt "$CRITICAL" ]; then
        warned=$pct
        urgent_id=$(notify-send -p -u critical -i battery-empty "$(t "Battery almost empty")" \
            "$pct % — $(t "plug in now, the laptop will soon go to sleep")")
    elif [ "$pct" -le "$LOW" ] && [ "$warned" -gt "$LOW" ]; then
        warned=$pct
        notify-send -u normal -i battery-low "$(t "Battery low")" "$pct %"
    fi
done
