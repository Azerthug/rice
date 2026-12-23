#!/usr/bin/env bash
# Night light: warmer screen colors in the evening (less blue light), with hyprsunset.
#   nightlight.sh on | off | toggle     right now (stays until the next scheduled change)
#   nightlight.sh auto on|off           automatic schedule, from EVENING to MORNING
#   nightlight.sh status                prints "on|off auto|manual"
#   nightlight.sh watch                 runs the schedule (started by hyprland.lua)
# Settings in ~/.config/rice/nightlight: AUTO=1 EVENING=21 MORNING=7 TEMP=4000
CONF="$HOME/.config/rice/nightlight"
NOW="${XDG_RUNTIME_DIR:-/tmp}/rice-nightlight"           # current state: on/off
AUTO=1 EVENING=21 MORNING=7 TEMP=4000                     # defaults; TEMP in kelvin (6500 = neutral)
[ -f "$CONF" ] && . "$CONF"

command -v hyprsunset >/dev/null || { echo "hyprsunset is missing: sudo pacman -S hyprsunset" >&2; exit 1; }

save() {
    mkdir -p "$(dirname "$CONF")"
    printf 'AUTO=%s\nEVENING=%s\nMORNING=%s\nTEMP=%s\n' "$AUTO" "$EVENING" "$MORNING" "$TEMP" > "$CONF"
}

daemon() {  # hyprsunset must run for hyprctl to reach it
    pgrep -x hyprsunset >/dev/null && return
    hyprsunset --identity >/dev/null 2>&1 &
    disown
    for _ in 1 2 3 4 5 6 7 8 9 10; do sleep 0.2; hyprctl hyprsunset identity >/dev/null 2>&1 && return; done
}

set_light() {
    daemon
    if [ "$1" = on ]; then hyprctl hyprsunset temperature "$TEMP" >/dev/null
    else hyprctl hyprsunset identity >/dev/null; fi
    echo "$1" > "$NOW"
    pkill -RTMIN+10 waybar 2>/dev/null; true
}

evening() {  # 0 = it's night-light time
    local h=$((10#$(date +%H)))
    if [ "$EVENING" -gt "$MORNING" ]; then [ "$h" -ge "$EVENING" ] || [ "$h" -lt "$MORNING" ]
    else [ "$h" -ge "$EVENING" ] && [ "$h" -lt "$MORNING" ]; fi
}

state() { cat "$NOW" 2>/dev/null || echo off; }

case "${1:-status}" in
    on|off) set_light "$1" ;;
    toggle) [ "$(state)" = on ] && set_light off || set_light on ;;
    auto)
        AUTO=$([ "${2:-on}" = on ] && echo 1 || echo 0); save
        if [ "$AUTO" = 1 ]; then evening && set_light on || set_light off; fi ;;
    status) echo "$(state) $([ "$AUTO" = 1 ] && echo auto || echo manual)" ;;
    watch)
        exec 9>"$NOW.lock"; flock -n 9 || exit 0          # one schedule at a time
        last=""
        while true; do
            [ -f "$CONF" ] && . "$CONF"
            want=$(evening && echo on || echo off)
            # only at the changes (evening, morning): a manual choice stays until then
            if [ "$AUTO" = 1 ] && [ "$want" != "$last" ]; then set_light "$want"; fi
            last=$want
            sleep 60
        done ;;
    *) echo "Usage: $0 on|off|toggle | auto on|off | status | watch" >&2; exit 1 ;;
esac
