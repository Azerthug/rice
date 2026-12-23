#!/usr/bin/env bash
# Rice language: English or French, for every on-screen text of the rice
# (panels, menus, notifications, bar, lock screen).
#
#   language.sh          menu to choose (also in the launcher: "Language")
#   language.sh en|fr    switches to that language
#   language.sh apply    writes the files that can't translate themselves (run at startup)
#
# The choice is stored in ~/.config/rice/lang. Texts are written in English in the code
# and translated with hypr/lib/fr.json. Apps (Zen, Thunderbird…) follow the system
# language instead, which this script doesn't change.
set -uo pipefail

HERE="$(dirname "$(readlink -f "$0")")"
CONF="$HOME/.config/rice"
STATE="$HOME/.local/state/rice"
mkdir -p "$CONF" "$STATE"

apply() {
    . "$HERE/../lib/i18n.sh"
    # Waybar can't call t(): its texts go in a small file that waybar/full.jsonc includes
    jq -n --arg muted "󰝟 $(t "muted")" \
          --arg bt_on "$(t "Bluetooth on — no device connected")" \
          --arg bt_off "$(t "Bluetooth off (right-click to turn it on)")" \
          --arg osk "$(t "On-screen keyboard")" --arg power "$(t "Power menu")" '{
        "pulseaudio": { "format-muted": $muted },
        "bluetooth": { "tooltip-format": $bt_on, "tooltip-format-off": $bt_off },
        "custom/osk": { "tooltip-format": $osk },
        "custom/power": { "tooltip-format": $power }
    }' > "$STATE/waybar-texts.json.tmp" && mv "$STATE/waybar-texts.json.tmp" "$STATE/waybar-texts.json"
}

switch() {
    printf '%s\n' "$1" > "$CONF/lang"
    apply
    "$HERE/theme.sh" apply >/dev/null 2>&1          # lock screen texts
    pkill -f "waybar -c $HOME/.config/waybar/full.jsonc"   # waybar-autohide.sh starts it again
    . "$HERE/../lib/i18n.sh"
    notify-send -t 3000 "$(t "Language")" "$(t "The rice is now in English. Open panels and menus change the next time they open.")"
}

case "${1:-menu}" in
    apply) apply ;;
    en|fr) switch "$1" ;;
    menu)
        current="$(cat "$CONF/lang" 2>/dev/null || echo en)"
        mark() { [ "$current" = "$1" ] && echo "  ✓" || true; }
        choice="$(printf '%s\n' "English$(mark en)" "Français$(mark fr)" |
            rofi -dmenu -i -p "Language / Langue" -theme "$HOME/.config/rofi/launcher.rasi" \
                 -theme-str 'configuration { show-icons: false; } window { width: 340px; } listview { lines: 2; }')" || exit 0
        case "$choice" in
            English*)  switch en ;;
            Français*) switch fr ;;
        esac ;;
    *) echo "Usage: $0 [en|fr|apply]" >&2; exit 1 ;;
esac
