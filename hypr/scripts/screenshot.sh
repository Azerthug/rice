#!/usr/bin/env bash
# SUPER + Maj + S : sélection d'une zone tout de suite, et un panneau discret à gauche de l'écran
# (il se déplie au survol) pour choisir photo ou vidéo, zone, fenêtre ou écran entier.
# Tout est dans hypr/capture/capture.py ; ce script gère juste les cas « déjà en cours ».

# Une vidéo est en cours : le raccourci l'arrête (wf-recorder finit proprement le fichier sur SIGINT)
if pid="$(pgrep -x wf-recorder)"; then
    kill -INT $pid
    notify-send -t 4000 "Vidéo enregistrée" "Dans $(xdg-user-dir VIDEOS 2>/dev/null | sed "s|^$HOME|~|")"
    exit 0
fi
# L'outil est déjà ouvert : on n'en ouvre pas un deuxième
pgrep -f "capture/capture.py" >/dev/null && exit 0
exec python3 "$HOME/.config/hypr/capture/capture.py"
