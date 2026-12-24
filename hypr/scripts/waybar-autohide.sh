#!/usr/bin/env bash
# Starts Waybar and only shows it when needed. It takes up no space on screen.
#
#   • nothing on screen most of the time
#   • workspace change: the grid and the window name, for a short moment (mini.jsonc)
#   • cursor at the top edge, or launcher open: the whole bar (mini.jsonc + full.jsonc)
#
# Usage:
#   waybar-autohide.sh        starts the bars and the watcher (started by Hyprland)
#   waybar-autohide.sh pin    pins / unpins the whole bar
#
# Needs: socat. The Waybar configs use "on-sigusr1": "show", "on-sigusr2": "hide".
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

RUN="${XDG_RUNTIME_DIR:-/tmp}"
PIN="$RUN/waybar-pin"

if [ "${1:-}" = "pin" ]; then
    if [ -e "$PIN" ]; then
        rm -f "$PIN"
        notify-send -t 1500 "$(t "Bar")" "$(t "Auto-hide on")"
    else
        touch "$PIN"
        notify-send -t 1500 "$(t "Bar")" "$(t "Bar pinned")"
    fi
    exit 0
fi

# One instance at a time
exec 9>"$RUN/waybar-autohide.lock"
flock -n 9 || exit 0

EDGE="${EDGE:-1}"              # the cursor must be at y <= EDGE to show the bar
ZONE="${ZONE:-56}"             # while y <= ZONE, it stays (height + margin)
GRACE_MS="${GRACE_MS:-600}"    # delay before hiding when the cursor moves away
REVEAL_MS="${REVEAL_MS:-1500}" # how long the grid shows after a workspace change
TICK="${TICK:-0.15}"           # how often to check (seconds)

declare -A pid shown asserted

# Plugin so that only the islands catch the mouse (waybar/islands.c), compiled when it changed
ISLANDS_SRC="$HOME/.config/waybar/islands.c"
ISLANDS="$HOME/.local/state/rice/bin/waybar-islands.so"
if [ "$(readlink -f "$ISLANDS_SRC")" -nt "$ISLANDS" ]; then
    mkdir -p "${ISLANDS%/*}"
    cc -shared -fPIC -O2 -Wall -o "$ISLANDS.tmp" "$ISLANDS_SRC" $(pkg-config --cflags --libs gtk+-3.0) \
        && mv "$ISLANDS.tmp" "$ISLANDS"
fi

launch() {
    GTK_MODULES="$( [ -f "$ISLANDS" ] && echo "$ISLANDS" )" \
        waybar -c "$HOME/.config/waybar/$1.jsonc" 9>&- >/dev/null 2>&1 &
    pid[$1]=$!
    shown[$1]=0
    asserted[$1]=0
}

# A signal received before Waybar is ready would kill it: check that it handles them
ready() {
    local key value
    while read -r key value; do
        [ "$key" = SigCgt: ] && { (( 16#$value & 0x200 )); return; }
    done 2>/dev/null <"/proc/${pid[$1]}/status"
    return 1
}

# Shows (1) or hides (0) a bar; the order is repeated every 3 s to be safe
set_bar() {
    kill -0 "${pid[$1]}" 2>/dev/null || { sleep 1; launch "$1"; }
    [ "$2" != "${shown[$1]}" ] || [ $(( now - asserted[$1] )) -gt 3000 ] || return
    ready "$1" || return
    if [ "$2" = 1 ]; then kill -USR1 "${pid[$1]}"; else kill -USR2 "${pid[$1]}"; fi
    shown[$1]=$2
    asserted[$1]=$now
}

"$(dirname "$(readlink -f "$0")")/language.sh" apply      # translated bar texts
# A panel opened from the bar (quick panel, music player) is open: the bar stays
panel_open() {
    local f pid
    for f in "$RUN/rice-quick" "$RUN/rice-music"; do
        pid="$(cut -d' ' -f1 "$f" 2>/dev/null)"           # the file is "PID [page]", no newline
        [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && return 0
    done
    return 1
}

launch mini
launch full
exec {events}< <(exec 9>&-; exec socat -U - "UNIX-CONNECT:$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock")
socat_pid=$!
trap 'kill "${pid[@]}" "$socat_pid" 2>/dev/null' EXIT
trap 'exit 0' TERM INT

full=0
hide_at=0
reveal_until=0

while true; do
    # Waits for a Hyprland event, at most TICK seconds, then reads the ones that follow
    moved=0
    wait_for="$TICK"
    while true; do
        read -r -t "$wait_for" -u "$events" line
        rc=$?
        [ $rc -eq 0 ] || break
        case "$line" in "workspacev2>>"*) moved=1 ;; esac
        wait_for=0.005
    done
    [ $rc -gt 128 ] || exit 0          # Hyprland has stopped

    t="${EPOCHREALTIME/[.,]/}"
    now=$(( t / 1000 ))
    [ $moved = 1 ] && reveal_until=$(( now + REVEAL_MS ))

    pos="$(hyprctl cursorpos 2>/dev/null)"      # "x, y"
    y="${pos##*, }"
    y="${y%%.*}"
    case "$y" in ''|*[!0-9-]*) y=9999 ;; esac

    if [ -e "$PIN" ]; then
        full=1
    elif [ "$y" -le "$EDGE" ] || { [ $full = 1 ] && [ "$y" -le "$ZONE" ]; } || pidof -q fuzzel rofi || panel_open; then
        full=1; hide_at=$(( now + GRACE_MS ))
    elif [ "$now" -ge "$hide_at" ]; then
        full=0
    fi

    mini=$full
    [ "$now" -lt "$reveal_until" ] && mini=1
    set_bar mini $mini
    set_bar full $full
done
