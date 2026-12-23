#!/usr/bin/env bash
# Volume, microphone and brightness keys: changes the value, then shows the bubble (hypr/osd/osd.py).
#   osd.sh volume up|down|mute
#   osd.sh mic mute
#   osd.sh brightness up|down
PIPE="${XDG_RUNTIME_DIR:-/tmp}/rice-osd"
SINK=@DEFAULT_AUDIO_SINK@ SOURCE=@DEFAULT_AUDIO_SOURCE@

level() {  # "Volume: 0.45 [MUTED]" → "45 1"
    wpctl get-volume "$1" | awk '{ printf "%d %d", $2 * 100 + 0.5, /MUTED/ }'
}

case "$1 ${2:-}" in
    "volume up")       wpctl set-mute "$SINK" 0; wpctl set-volume -l 1.0 "$SINK" 5%+; msg="volume $(level "$SINK")" ;;
    "volume down")     wpctl set-volume "$SINK" 5%-; msg="volume $(level "$SINK")" ;;
    "volume mute")     wpctl set-mute "$SINK" toggle; msg="volume $(level "$SINK")" ;;
    "mic mute")        wpctl set-mute "$SOURCE" toggle; msg="mic $(level "$SOURCE")" ;;
    "brightness up")   brightnessctl -q -c backlight set 5%+; msg="brightness $(brightnessctl -c backlight -m | cut -d, -f4 | tr -d %)" ;;
    "brightness down") brightnessctl -q -c backlight set 5%- -n 3%; msg="brightness $(brightnessctl -c backlight -m | cut -d, -f4 | tr -d %)" ;;
    *) echo "Usage: $0 volume up|down|mute | mic mute | brightness up|down" >&2; exit 1 ;;
esac

# The bubble is optional: if osd.py isn't running, the key still works (and nothing blocks)
[ -p "$PIPE" ] && timeout 0.3 sh -c 'printf "%s\n" "$1" > "$2"' sh "$msg" "$PIPE"
exit 0
