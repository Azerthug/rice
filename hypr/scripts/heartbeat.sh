#!/usr/bin/env bash
# Syncs the beating animated wallpaper (SKIPPED A BEAT) to a pulse.
#
#   heartbeat.sh 72      the heart beats at 72 BPM (and remembers it)
#   heartbeat.sh apply   applies the last pulse again (run by wallpaper.sh)
#   heartbeat.sh         shows the stored pulse
#
# Does nothing if the current wallpaper has no .beat file next to it (length of one beat
# in the video, in seconds). The speed changes smoothly, without breaking the loop.
# A .speed file instead sets a fixed speed, without following the pulse (e.g. 1: original speed).
set -uo pipefail

STATE="$HOME/.local/state/rice"
SOCK="$XDG_RUNTIME_DIR/rice-mpv.sock"
mkdir -p "$STATE"

case "${1:-}" in
    '')    cat "$STATE/bpm" 2>/dev/null || echo "none"; exit 0 ;;
    apply) ;;
    *[!0-9.]*) echo "Usage: $0 BPM | apply" >&2; exit 1 ;;
    *)     printf '%s\n' "$1" > "$STATE/bpm" ;;
esac

file="$(cat "$STATE/wallpaper" 2>/dev/null)"
fixed="$(cat "${file%.*}.speed" 2>/dev/null)"
if [ -z "$fixed" ]; then
    bpm="$(cat "$STATE/bpm" 2>/dev/null)" || exit 0
    beat="$(cat "${file%.*}.beat" 2>/dev/null)" || exit 0
fi

# One transition at a time: the most recent one wins
exec 9>"$XDG_RUNTIME_DIR/rice-heartbeat.lock"
flock 9

mpv() { printf '%s\n' "$1" | socat -t 1 - "UNIX-CONNECT:$SOCK" 2>/dev/null; }

# Wait until mpvpaper is ready (just after a wallpaper change)
for _ in $(seq 30); do mpv '{"command":["get_property","speed"]}' | grep -q '"error":"success"' && break; sleep 0.1; done

# speed = pulse × length of one beat in the video / 60, between 0.5 and 4
if [ -n "$fixed" ]; then
    target="$fixed"
else
    target="$(awk -v b="$bpm" -v p="$beat" 'BEGIN { s = b * p / 60; if (s < 0.5) s = 0.5; if (s > 4) s = 4; printf "%.4f", s }')"
fi
from="$(mpv '{"command":["get_property","speed"]}' | jq -r '.data // 1' 2>/dev/null)"
for k in $(seq 1 20); do                  # over 2 seconds, like a heart speeding up
    v="$(awk -v a="${from:-1}" -v b="$target" -v k="$k" 'BEGIN { t = k / 20; t = t * t * (3 - 2 * t); printf "%.4f", a + (b - a) * t }')"
    mpv "{\"command\":[\"set_property\",\"speed\",$v]}" >/dev/null
    sleep 0.1
done
