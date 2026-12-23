#!/usr/bin/env bash
# Installs Greenlight (play your Xbox remotely) and its launcher entry.
set -euo pipefail

APP=io.github.unknownskl.greenlight
HERE="$(cd "$(dirname "$0")" && pwd)"
command -v flatpak >/dev/null || { echo "flatpak is needed: sudo pacman -S flatpak"; exit 1; }

flatpak info "$APP" >/dev/null 2>&1 || flatpak install -y flathub "$APP"

# Replaces the package's entry, which starts without graphics acceleration
menu="$HOME/.local/share/applications"
mkdir -p "$menu"
rm -f "$menu/$APP.desktop"
sed "s|@HOME@|$HOME|" "$HERE/$APP.desktop" > "$menu/$APP.desktop"
echo "Ready: \"Xbox (Greenlight)\" is in the launcher."
