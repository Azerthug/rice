#!/usr/bin/env bash
# Capture d'une zone choisie à la souris (ou au doigt) : copiée dans le presse-papiers
# et enregistrée dans ~/Images. Échap ou clic droit pour annuler.
set -uo pipefail

. "$HOME/.local/state/rice/colors.sh" 2>/dev/null
dir="$HOME/Images"; mkdir -p "$dir"
file="$dir/capture-$(date +%F-%H%M%S).png"

# Sélection aux couleurs du thème : contour accent, zone sombre autour
zone="$(slurp -d -b "${base:-1d161b}88" -c "${accent:-ffbddb}ff" -s 00000000 -w 2)" || exit 0
grim -g "$zone" "$file" || { notify-send -u critical "Capture" "La capture a échoué"; exit 1; }
wl-copy --type image/png < "$file"
notify-send -i "$file" -t 3000 "Capture copiée" "Enregistrée dans ~/Images"
