#!/usr/bin/env bash
# Lid of the laptop: closing it locks the session and turns the screen off (no suspend);
# opening it turns the screen back on, on the lock screen.
# Safety net: if the lid stays closed SAFETY_MIN minutes on battery, the laptop suspends
# (so it doesn't drain and heat up in a bag). On the charger it never suspends.
#
#   lid.sh close | open          called by hyprland.lua on the "Lid Switch" events
#   lid.sh safety [on|off]       turns the safety net on / off (no argument: toggles)
#                                (alias in the terminal: lidsleep, see kitty/rice.bash)
#
# For the laptop not to suspend right away, logind must ignore the lid: see the README,
# "Closing the lid" (/etc/systemd/logind.conf.d/rice-lid.conf).
HERE="$(dirname "$(readlink -f "$0")")"
. "$HERE/../lib/i18n.sh"
SCREEN=eDP-1                                  # the built-in screen (hyprctl monitors)
SAFETY_MIN=10                                 # minutes closed on battery before suspending
OFF="$HOME/.config/rice/lid-no-suspend"       # exists = safety net turned off
TIMER="${XDG_RUNTIME_DIR:-/tmp}/rice-lid-timer"   # PID of the waiting countdown

stop_timer()  { [ -f "$TIMER" ] && kill "$(cat "$TIMER")" 2>/dev/null; rm -f "$TIMER"; }

case "${1:-}" in
    close)
        setsid -f "$HERE/lock.sh" >/dev/null 2>&1 </dev/null
        sleep 1                    # let hyprlock appear before the screen goes dark
        hyprctl dispatch "hl.dsp.dpms({ action = \"off\", monitor = \"$SCREEN\" })" >/dev/null
        stop_timer
        if [ ! -e "$OFF" ]; then
            # countdown in the background; checked again at the end (lid, charger, setting)
            setsid -f bash -c '
                echo $$ > "$1"
                sleep "$2"
                rm -f "$1"
                grep -q closed /proc/acpi/button/lid/*/state 2>/dev/null || exit 0
                [ "$(cat /sys/class/power_supply/AC*/online 2>/dev/null | head -1)" = 0 ] || exit 0
                [ -e "$3" ] && exit 0
                systemctl suspend' _ "$TIMER" $((SAFETY_MIN * 60)) "$OFF" >/dev/null 2>&1 </dev/null
        fi ;;
    open)
        stop_timer
        hyprctl dispatch "hl.dsp.dpms({ action = \"on\", monitor = \"$SCREEN\" })" >/dev/null ;;
    safety)
        want="${2:-toggle}"
        [ "$want" = toggle ] && { [ -e "$OFF" ] && want=on || want=off; }
        if [ "$want" = off ]; then
            mkdir -p "${OFF%/*}" && touch "$OFF"
            msg="$(t "Closed lid: never suspends")"
        else
            rm -f "$OFF"
            msg="$(t "Closed lid: suspends after {n} min on battery" | sed "s/{n}/$SAFETY_MIN/")"
        fi
        echo "$msg"
        notify-send -t 2500 "$(t "Lid")" "$msg" ;;
    *)  echo "Usage: $0 close | open | safety [on|off]" >&2; exit 1 ;;
esac
