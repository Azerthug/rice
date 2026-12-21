#!/usr/bin/env bash
# Installe Greenlight (jouer à sa Xbox à distance) et son entrée dans le lanceur.
set -euo pipefail

APP=io.github.unknownskl.greenlight
HERE="$(cd "$(dirname "$0")" && pwd)"
command -v flatpak >/dev/null || { echo "Il faut flatpak : sudo pacman -S flatpak"; exit 1; }

flatpak info "$APP" >/dev/null 2>&1 || flatpak install -y flathub "$APP"

# Remplace l'entrée du paquet, qui se lance sans accélération graphique
menu="$HOME/.local/share/applications"
mkdir -p "$menu"
rm -f "$menu/$APP.desktop"
sed "s|@HOME@|$HOME|" "$HERE/$APP.desktop" > "$menu/$APP.desktop"
echo "C'est prêt : « Xbox (Greenlight) » dans le lanceur."
