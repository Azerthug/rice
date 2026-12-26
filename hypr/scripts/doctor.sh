#!/usr/bin/env bash
# Rice health check: is everything that should run running, and is anything left over?
#   doctor.sh          checks and explains (terminal alias: ricecheck)
#   doctor.sh --fix    also restarts what is missing and removes leftovers
# Use it after an update, or when something in the rice stops working.
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"
HERE="$HOME/.config/hypr"
S="$HERE/scripts"
RUN="${XDG_RUNTIME_DIR:-/tmp}"
FIX=0; [ "${1:-}" = --fix ] && FIX=1
ok=0 bad=0 warn=0

G=$'\e[32m' R=$'\e[31m' Y=$'\e[33m' D=$'\e[2m' B=$'\e[1m' N=$'\e[0m'
pass()   { printf '  %s✓%s %s\n' "$G" "$N" "$1"; ok=$((ok + 1)); }
fail()   { printf '  %s✗%s %s %s%s%s\n' "$R" "$N" "$1" "$D" "$2" "$N"; bad=$((bad + 1)); }
note()   { printf '  %s!%s %s %s%s%s\n' "$Y" "$N" "$1" "$D" "$2" "$N"; warn=$((warn + 1)); }
title()  { printf '\n%s%s%s\n' "$B" "$1" "$N"; }
start()  { setsid "$@" >/dev/null 2>&1 </dev/null & }     # restart detached from this terminal

# check LABEL TEST RESTART...: TEST is a command; RESTART (optional) runs with --fix
check() {
    local label="$1" test="$2"; shift 2
    if eval "$test" >/dev/null 2>&1; then
        pass "$label"
    elif [ "$FIX" = 1 ] && [ $# -gt 0 ]; then
        start "$@"; sleep 1
        if eval "$test" >/dev/null 2>&1; then
            printf '  %s↻%s %s %s(%s)%s\n' "$Y" "$N" "$label" "$D" "$(t "restarted")" "$N"; warn=$((warn + 1))
        else
            fail "$label" "$(t "still not running after a restart")"
        fi
    else
        fail "$label" "$( [ $# -gt 0 ] && t "not running (ricecheck --fix restarts it)" || t "not running")"
    fi
}
running() { pgrep -u "$UID" -f -- "$1"; }

if [ -z "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then
    echo "$(t "Run this inside the Hyprland session (not over SSH or in a TTY).")"; exit 1
fi

title "$(t "Hyprland")"
errors="$(hyprctl configerrors 2>/dev/null | grep -v '^$')"
if [ -z "$errors" ]; then pass "$(t "configuration loads without errors")"
else fail "$(t "configuration errors:")" ""; printf '      %s\n' "$errors" | head -5; fi

title "$(t "Bar")"
check "$(t "auto-hide")"                     'running "scripts/waybar-autohide.sh"'  "$S/waybar-autohide.sh"
check "$(t "the two bars")"                  '[ "$(pgrep -u "$UID" -fc "waybar -c")" -ge 2 ]'
check "$(t "top edge sensor")"               'running "top-edge.py"'
check "$(t "islands plugin (click-through gaps)")" \
    'grep -q waybar-islands "/proc/$(pgrep -u "$UID" -xo waybar)/maps"'

title "$(t "Background programs")"
check "$(t "power button reserved")"         'systemd-inhibit --list --no-legend | grep -q "handled by the rice"'  "$S/power-key.sh"
check "$(t "volume / brightness bubble")"    'running "osd/osd.py"'                  "$HERE/osd/osd.py"
check "$(t "battery warnings")"              'running "battery-watch.sh"'            "$S/battery-watch.sh"
check "$(t "type to search")"                'running "typeahead/typeahead.py"'      "$HERE/typeahead/typeahead.py"
check "$(t "night light schedule")"          'running "nightlight.sh watch"'         "$S/nightlight.sh" watch
check "$(t "notifications")"                 'pgrep -u "$UID" -x mako'               mako
check "$(t "lock when idle")"                'pgrep -u "$UID" -x hypridle'           hypridle
check "$(t "admin password windows")"        'systemctl --user is-active -q hyprpolkitagent' systemctl --user start hyprpolkitagent
check "$(t "wallpaper")"                     'pgrep -u "$UID" -x "mpvpaper|hyprpaper"' "$S/wallpaper.sh" restore
check "$(t "clipboard history")"             '[ "$(pgrep -u "$UID" -fc "wl-paste --type")" -ge 2 ]'
check "$(t "screen rotation")"               'running "scripts/autorotate.sh"'       "$S/autorotate.sh"
check "$(t "SSH key agent")"                 'systemctl --user is-active -q ssh-agent.socket' systemctl --user start ssh-agent.socket
[ -f "$HOME/.config/rice/withings.json" ] &&
    check "$(t "heart rate (watch)")"        'running "withings.py watch"'           "$HERE/heart/withings.py" watch
[ -e "$RUN/rice-tablet" ] &&
    check "$(t "tablet mode interface")"     'running "tablet/shell.py"'             "$S/tablet.sh" sync

title "$(t "Leftovers")"
# A program of the rice whose parent has stopped (adopted by the system): forgotten copies
orphans=""
for p in $(pgrep -u "$UID" -f "socat -U - UNIX-CONNECT:$RUN/hypr|ws-grid-status.sh|top-edge.py"); do
    [ "$(ps -o ppid= -p "$p" | tr -d ' ')" = 1 ] && orphans+="$p "
done
if [ -z "$orphans" ]; then pass "$(t "no forgotten copies")"
elif [ "$FIX" = 1 ]; then kill $orphans 2>/dev/null; note "$(t "forgotten copies removed:")" "$orphans"
else fail "$(t "forgotten copies (ricecheck --fix removes them):")" "$orphans"; fi
# Programs meant to run once
for n in osd/osd.py battery-watch.sh typeahead/typeahead.py "nightlight.sh watch"; do
    c="$(pgrep -u "$UID" -fc -- "$n")"
    [ "$c" -gt 1 ] && note "$n $(t "runs several times:")" "$c"
done
true

title "$(t "System")"
if [ ! -d "/lib/modules/$(uname -r)" ]; then
    note "$(t "the kernel was updated: restart soon")" "$(t "until then, new USB devices or drivers may not load")"
fi
use="$(df --output=pcent / | tail -1 | tr -dc 0-9)"
if [ "$use" -lt 85 ]; then pass "$(t "disk:") $use %"
else note "$(t "disk:") $use %" "$(t "almost full: sudo paccache -rk1 frees the package cache")"; fi
rule=/etc/udev/rules.d/70-rice-charge-limit.rules
if [ -f "$rule" ] && ! grep -q 'ACTION=="add"' "$rule"; then
    note "$(t "charge limit rule is outdated")" "sudo bash ~/dotfiles/hypr/power/charge-install.sh"
fi
if [ -f /etc/systemd/logind.conf.d/rice-lid.conf ]; then pass "$(t "closing the lid locks (no suspend)")"
else note "$(t "closing the lid still suspends")" "$(t "see the README, \"Closing the lid\"")"; fi
check "$(t "theme colors")"                  '[ -s "$HOME/.local/state/rice/colors.sh" ]'  "$S/theme.sh" apply

echo
summary="$ok OK"; [ $warn -gt 0 ] && summary+=", $Y$warn !$N"; [ $bad -gt 0 ] && summary+=", $R$bad ✗$N"
printf '%s\n' "$summary"
[ $bad -eq 0 ]
