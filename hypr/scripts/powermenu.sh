#!/usr/bin/env bash
# Menu d'alimentation via fuzzel.

# Plus gros en mode tablette
size=()
[ -e "${XDG_RUNTIME_DIR:-/tmp}/rice-tablet" ] && size=(--line-height=52 --width=30 --lines=6)

choice="$(printf '%s\n' \
    "󰌾  Verrouiller" \
    "󰤄  Veille" \
    "󰍃  Quitter la session" \
    "  Basculer vers GNOME" \
    "󰜉  Redémarrer" \
    "󰐥  Éteindre" \
    | fuzzel --dmenu "${size[@]}" --prompt "⏻ ")"

case "$choice" in
    *Verrouiller*)  "$HOME/.config/hypr/scripts/lock.sh" ;;
    *Veille*)       systemctl suspend ;;
    *Quitter*)      loginctl terminate-session "${XDG_SESSION_ID:-self}" ;;
    *GNOME*)        "$HOME/.config/hypr/scripts/switch-session.sh" gnome ;;
    *Redémarrer*)   systemctl reboot ;;
    *Éteindre*)     systemctl poweroff ;;
esac
