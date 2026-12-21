#!/usr/bin/env bash
# Ajoute un site au lanceur, dans sa propre fenêtre.
#   add.sh NOM ADRESSE "Nom affiché" [ADRESSE DE L'ICÔNE]
#   add.sh duolingo https://www.duolingo.com Duolingo https://…/icon.png
#   add.sh --remove NOM
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/256x256/apps"

if [ "${1:-}" = --remove ]; then
    rm -f "$APPS/rice.webapp.$2.desktop" "$ICONS/rice.webapp.$2.png"
    echo "Retiré du lanceur. Les données de connexion restent dans ~/.local/share/rice-webapps/$2"
    exit 0
fi
[ $# -ge 3 ] || { sed -n '2,5p' "$0"; exit 1; }
name="$1" url="$2" label="$3" icon_url="${4:-}"
case "$name" in *[!a-z0-9-]*) echo "NOM : minuscules, chiffres et tirets seulement"; exit 1 ;; esac

mkdir -p "$APPS" "$ICONS"
icon=applications-internet
if [ -n "$icon_url" ]; then
    tmp="$(mktemp)"
    # L'icône est téléchargée ici, jamais mise dans le repo (c'est le logo du site)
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
Comment=$url dans sa propre fenêtre
Exec=$HERE/webapp.py $name $url
Icon=$icon
StartupWMClass=rice.webapp.$name
Categories=Network;
Keywords=$name;web;
DESKTOP
echo "« $label » est dans le lanceur."
