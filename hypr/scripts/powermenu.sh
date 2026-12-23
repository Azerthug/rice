#!/usr/bin/env bash
# Power menu, with fuzzel.
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

# Bigger in tablet mode
size=()
[ -e "${XDG_RUNTIME_DIR:-/tmp}/rice-tablet" ] && size=(--line-height=52 --width=30 --lines=6)

lock="$(t "Lock")" sleep_="$(t "Sleep")" logout="$(t "Log out")" gnome="$(t "Switch to GNOME")"
reboot="$(t "Restart")" off="$(t "Shut down")"
choice="$(printf '%s\n' "󰌾  $lock" "󰤄  $sleep_" "󰍃  $logout" "  $gnome" "󰜉  $reboot" "󰐥  $off" \
    | fuzzel --dmenu "${size[@]}" --prompt "⏻ ")"

case "${choice#*  }" in
    "$lock")    "$HOME/.config/hypr/scripts/lock.sh" ;;
    "$sleep_")  systemctl suspend ;;
    "$logout")  loginctl terminate-session "${XDG_SESSION_ID:-self}" ;;
    "$gnome")   "$HOME/.config/hypr/scripts/switch-session.sh" gnome ;;
    "$reboot")  systemctl reboot ;;
    "$off")     systemctl poweroff ;;
esac
