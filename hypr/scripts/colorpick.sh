#!/usr/bin/env bash
# Color picker (SUPER + Shift + C): click anywhere, the color code is copied (e.g. #ffbddb).
# The notification shows a sample of the color. Needs hyprpicker.
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

command -v hyprpicker >/dev/null || {
    notify-send "$(t "Color picker")" "$(t "Install hyprpicker first: sudo pacman -S hyprpicker")"; exit 1; }
color="$(hyprpicker -a -f hex 2>/dev/null)"
[ -n "$color" ] || exit 0                         # Escape: nothing picked
swatch="${XDG_RUNTIME_DIR:-/tmp}/rice-color.png"
magick -size 64x64 "xc:$color" "$swatch" 2>/dev/null
notify-send -u low -t 3000 -i "$swatch" "$color" "$(t "Copied to the clipboard")"
