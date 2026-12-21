#!/usr/bin/env bash
# Bascule entre les sessions Hyprland et GNOME.
# Usage : switch-session.sh gnome|hyprland
# Marche depuis les deux sessions (installé aussi dans ~/.local/bin).

TARGET="${1:-}"
case "$TARGET" in
    gnome|hyprland) ;;
    *) echo "Usage: $0 gnome|hyprland" >&2; exit 1 ;;
esac

# Les noms de session sont ceux des fichiers /usr/share/wayland-sessions/*.desktop
if [ ! -f "/usr/share/wayland-sessions/${TARGET}.desktop" ]; then
    notify-send "Session" "Session « ${TARGET} » introuvable dans /usr/share/wayland-sessions"
    exit 1
fi

# Demande à GDM de présélectionner la session au prochain login
busctl call org.freedesktop.Accounts "/org/freedesktop/Accounts/User$(id -u)" \
    org.freedesktop.Accounts.User SetSession s "$TARGET" \
    || { notify-send "Session" "Impossible de changer la session"; exit 1; }

notify-send "Session" "Déconnexion vers ${TARGET}…"
sleep 1
loginctl terminate-session "${XDG_SESSION_ID:-self}"
