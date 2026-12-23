#!/usr/bin/env bash
# Adds a website to the launcher, in its own window.
#   add.sh NAME ADDRESS "Display name" [ICON ADDRESS]
#   add.sh duolingo https://www.duolingo.com Duolingo https://…/icon.png
#   add.sh --remove NAME
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/256x256/apps"

if [ "${1:-}" = --remove ]; then
    rm -f "$APPS/rice.webapp.$2.desktop" "$ICONS/rice.webapp.$2.png"
    echo "Removed from the launcher. The login data stays in ~/.local/share/rice-webapps/$2"
    exit 0
fi
[ $# -ge 3 ] || { sed -n '2,5p' "$0"; exit 1; }
name="$1" url="$2" label="$3" icon_url="${4:-}"
case "$name" in *[!a-z0-9-]*) echo "NAME: lowercase letters, digits and dashes only"; exit 1 ;; esac

mkdir -p "$APPS" "$ICONS"
icon=applications-internet
if [ -n "$icon_url" ]; then
    tmp="$(mktemp)"
    # The icon is downloaded here, never put in the repo (it's the site's logo)
    if curl -sfL --max-time 20 "$icon_url" -o "$tmp" &&
       magick "$tmp[0]" -background none -resize 256x256 -gravity center -extent 256x256 "png:$ICONS/rice.webapp.$name.png"; then
        icon="rice.webapp.$name"
    fi
    rm -f "$tmp"
fi

cat > "$APPS/rice.webapp.$name.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=$label
Comment=$url in its own window
Exec=$HERE/webapp.py $name $url
Icon=$icon
StartupWMClass=rice.webapp.$name
Categories=Network;
Keywords=$name;web;
DESKTOP
echo "\"$label\" is in the launcher."
