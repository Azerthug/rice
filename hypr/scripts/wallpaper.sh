#!/usr/bin/env bash
# Changes the wallpaper (image or video).
#
#   wallpaper.sh set FILE      shows this file and remembers it
#   wallpaper.sh restore       puts back the last wallpaper (run at startup)
#
# With "set", the new wallpaper opens as a bubble from the cursor (transition/bubble.c).
# RICE_NO_TRANSITION=1 to change without a transition.
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
STATE="$HOME/.local/state/rice"
PIDFILE="$XDG_RUNTIME_DIR/rice-wallpaper.pid"
DEFAULT="$HERE/../wallpaper.png"
mkdir -p "$STATE"

. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"
fail() { notify-send "$(t "Wallpaper")" "$1"; echo "$1" >&2; exit 1; }

# One change at a time
exec 9>"$XDG_RUNTIME_DIR/rice-wallpaper.lock"
flock 9

case "${1:-}" in
    set)     file="$(readlink -f "${2:-}")" ;;
    restore) file="$(cat "$STATE/wallpaper" 2>/dev/null)"; [ -f "$file" ] || file="$(readlink -f "$DEFAULT")" ;;
    *) echo "Usage: $0 set FILE | restore" >&2; exit 1 ;;
esac
[ -f "$file" ] || fail "$(t "File not found:") $file"

case "${file,,}" in
    *.mp4|*.webm|*.mkv|*.mov|*.gif) video=1 ;;
    *) video=0 ;;
esac

raw="$XDG_RUNTIME_DIR/rice-transition.rgba"
# Bubble image, prepared in parallel (first frame if it's a video, the frame the video starts on)
prep=""
if [ "$1" = set ] && [ -z "${RICE_NO_TRANSITION:-}" ]; then
    if [ "$video" = 1 ]; then
        ffmpeg -v error -i "file:$file" -frames:v 1 -f image2pipe -c:v png - 9>&- </dev/null
    else
        cat "$file"
    fi 2>/dev/null | magick - -auto-orient -resize '1920x1200^>' -depth 8 -print '%w %h' "rgba:$raw" >"$raw.size" 2>/dev/null 9>&- &
    prep=$!
fi

# Reference still image: static wallpaper, lock screen and auto theme colors
tmp="$(mktemp --suffix=.png)"
trap 'rm -f "$tmp" "$raw" "$raw.size"' EXIT
if [ "$video" = 1 ]; then
    half="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "file:$file" | awk '{print $1 / 2}')"
    ffmpeg -v error -y -ss "${half:-0}" -i "file:$file" -frames:v 1 "$tmp" 9>&- </dev/null
else
    magick - -auto-orient -resize '1920x1200^>' -define png:compression-level=1 "png:$tmp" <"$file"
fi
[ -s "$tmp" ] || fail "$(t "Unreadable file:") $(basename "$file")"
cp "$tmp" "$STATE/current.png"

# Auto theme: the colors follow the wallpaper (before the transition, to tint it)
if [ "$(cat "$STATE/theme" 2>/dev/null || echo auto)" = auto ] || [ ! -f "$STATE/colors.sh" ]; then
    "$HERE/theme.sh" apply 9>&-
fi

# ── Transition: the new wallpaper opens as a bubble from the cursor ──
bubble=0
if [ -n "$prep" ] && bin="$("$HERE/../transition/build.sh" 2>/dev/null)"; then
    wait "$prep"
    size="$(cat "$raw.size" 2>/dev/null)"
    # Screen and cursor position, as a fraction of the screen size
    at="$(hyprctl -j monitors | jq -r --arg c "$(hyprctl cursorpos)" '
        ($c | split(", ") | map(tonumber)) as [$x, $y] | .[] | select(.focused)
        | .scale as $s | (if .transform % 2 == 1 then [.height, .width] else [.width, .height] end | map(. / $s)) as [$w, $h]
        | "\(.name) \(($x - .x) / $w) \(($y - .y) / $h)"' 2>/dev/null)"
    # Highlight in the theme colors
    accent="$(. "$STATE/colors.sh" 2>/dev/null; echo "${accent:-ffbddb}")"
    rgb="$((16#${accent:0:2})) $((16#${accent:2:2})) $((16#${accent:4:2}))"
    if [ -n "$size" ]; then
        # shellcheck disable=SC2086
        coproc BUBBLE { exec 9>&-; exec "$bin" "$raw" $size $rgb $at; }
        # Wait until the bubble covers the screen (the old wallpaper can then be replaced)
        read -r -t 5 -u "${BUBBLE[0]}" _ && bubble=1
    fi
fi

# Show the new wallpaper before closing the old one, to avoid a black screen
old="$(cat "$PIDFILE" 2>/dev/null)"
if [ "$video" = 1 ] && command -v mpvpaper >/dev/null; then
    # -p: pause when the wallpaper is hidden (battery)
    setsid mpvpaper -p -o "no-audio loop-file=inf hwdec=auto profile=fast panscan=1.0 input-ipc-server=$XDG_RUNTIME_DIR/rice-mpv.sock" '*' "$file" 9>&- </dev/null >/dev/null 2>&1 &
else
    setsid hyprpaper 9>&- </dev/null >/dev/null 2>&1 &
fi
new=$!

shown=0
for _ in $(seq 50); do
    kill -0 "$new" 2>/dev/null || break
    if hyprctl layers -j | jq -e --argjson p "$new" 'any(.. | objects; .pid? == $p)' >/dev/null; then
        shown=1; break
    fi
    sleep 0.1
done
if [ "$shown" = 0 ]; then
    kill "$new" 2>/dev/null
    [ -n "${BUBBLE_PID:-}" ] && kill "$BUBBLE_PID" 2>/dev/null
    fail "$(t "Could not show") $(basename "$file")"
fi
sleep 0.4    # time to draw the first frame
echo "$new" > "$PIDFILE"
if [ -n "$old" ] && [ "$old" != "$new" ]; then
    case "$(cat "/proc/$old/comm" 2>/dev/null)" in mpvpaper|hyprpaper) kill "$old" ;; esac
fi
echo "$file" > "$STATE/wallpaper"

# Beating wallpaper (.beat file next to the video): at the pace of the last known pulse
[ "$video" = 1 ] && "$HERE/heartbeat.sh" apply 9>&- &

# The real wallpaper is in place: the bubble can fade out
if [ -n "${BUBBLE_PID:-}" ]; then
    pid="$BUBBLE_PID"
    eval "exec ${BUBBLE[1]}>&-"
    wait "$pid" 2>/dev/null
fi
