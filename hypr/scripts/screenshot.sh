#!/usr/bin/env bash
# Menu de capture (SUPER + Maj + S) : photo ou vidéo, d'une zone, d'une fenêtre ou de l'écran.
# Photos : copiées dans le presse-papiers et enregistrées dans ~/Images.
# Vidéos : enregistrées dans ~/Videos (il faut wf-recorder) ; on les arrête en rappuyant
# sur SUPER + Maj + S. Échap annule à tout moment.
set -uo pipefail

. "$HOME/.local/state/rice/colors.sh" 2>/dev/null
shots="$HOME/Images"
videos="$(xdg-user-dir VIDEOS 2>/dev/null || echo "$HOME/Videos")"
mkdir -p "$shots" "$videos"
stamp="$(date +%F-%H%M%S)"

# Une vidéo est en cours : ce raccourci l'arrête (wf-recorder finit proprement le fichier sur SIGINT)
if pid="$(pgrep -x wf-recorder)"; then
    kill -INT $pid
    notify-send -t 4000 "Vidéo enregistrée" "Dans ${videos/#$HOME/\~}"
    exit 0
fi

zone() {   # sélection à la souris (ou au doigt), aux couleurs du thème
    slurp -d -b "${base:-1d161b}88" -c "${accent:-ffbddb}ff" -s 00000000 -w 2
}
window() { # la fenêtre active, au format de grim et wf-recorder (« x,y largeurxhauteur »)
    hyprctl activewindow -j | jq -r 'select(.at) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"'
}
screen_name() {
    hyprctl monitors -j | jq -r '.[] | select(.focused) | .name'
}

photo() {  # $1 : zone au format grim ; vide = écran entier
    local file="$shots/capture-$stamp.png"
    if [ -n "$1" ]; then grim -g "$1" "$file"; else grim -o "$(screen_name)" "$file"; fi ||
        { notify-send -u critical "Capture" "La capture a échoué"; exit 1; }
    wl-copy --type image/png < "$file"
    notify-send -i "$file" -t 3000 "Capture copiée" "Enregistrée dans ~/Images"
}

video() {  # $1 : zone ; vide = écran entier
    command -v wf-recorder >/dev/null ||
        { notify-send -u critical "Vidéo" "Installe d'abord wf-recorder : sudo pacman -S wf-recorder"; exit 1; }
    local file="$videos/video-$stamp.mp4"
    notify-send -t 4000 "Enregistrement en cours" "SUPER + Maj + S pour arrêter"
    sleep 0.6                                  # laisse la notification partir de l'image
    if [ -n "$1" ]; then
        wf-recorder -g "$1" -f "$file" >/dev/null 2>&1 &
    else
        wf-recorder -o "$(screen_name)" -f "$file" >/dev/null 2>&1 &
    fi
    disown
}

active="$(window)"                             # avant d'ouvrir le menu
choice="$(printf '%s\n' \
    "  Photo d'une zone" \
    "  Photo de la fenêtre" \
    "  Photo de l'écran" \
    "  Vidéo d'une zone" \
    "  Vidéo de la fenêtre" \
    "  Vidéo de l'écran" |
    rofi -dmenu -i -p "Capture" -theme "$HOME/.config/rofi/launcher.rasi" \
         -theme-str 'configuration { show-icons: false; } window { width: 340px; } listview { lines: 6; }')" || exit 0

case "$choice" in
    *"Photo d'une zone"*)     z="$(zone)" || exit 0; photo "$z" ;;
    *"Photo de la fenêtre"*)  photo "$active" ;;
    *"Photo de l'écran"*)     sleep 0.2; photo "" ;;
    *"Vidéo d'une zone"*)     z="$(zone)" || exit 0; video "$z" ;;
    *"Vidéo de la fenêtre"*)  video "$active" ;;
    *"Vidéo de l'écran"*)     video "" ;;
esac
