#!/usr/bin/env bash
# Switches between the Hyprland and GNOME sessions.
# Usage: switch-session.sh gnome|hyprland
# Works from both sessions (also installed in ~/.local/bin).
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh" 2>/dev/null || t() { printf '%s' "$1"; }

TARGET="${1:-}"
case "$TARGET" in
    gnome|hyprland) ;;
    *) echo "Usage: $0 gnome|hyprland" >&2; exit 1 ;;
esac

# Session names are those of the /usr/share/wayland-sessions/*.desktop files
if [ ! -f "/usr/share/wayland-sessions/${TARGET}.desktop" ]; then
    notify-send "Session" "$(t "Session not found in /usr/share/wayland-sessions"): ${TARGET}"
    exit 1
fi

# Ask GDM to preselect the session at the next login
busctl call org.freedesktop.Accounts "/org/freedesktop/Accounts/User$(id -u)" \
    org.freedesktop.Accounts.User SetSession s "$TARGET" \
    || { notify-send "Session" "$(t "Could not change the session")"; exit 1; }

notify-send "Session" "$(t "Logging out to") ${TARGET}…"
sleep 1
loginctl terminate-session "${XDG_SESSION_ID:-self}"
