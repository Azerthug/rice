#!/usr/bin/env bash
# Suit l'accéléromètre (iio-sensor-proxy) et note l'orientation.
# L'écran ne tourne qu'en mode tablette, et seulement si la rotation n'est pas verrouillée.

RUN="${XDG_RUNTIME_DIR:-/tmp}"
HERE="$(dirname "$(readlink -f "$0")")"

command -v monitor-sensor >/dev/null || { notify-send "autorotate" "monitor-sensor introuvable (paquet iio-sensor-proxy)"; exit 1; }

# Si la rotation paraît inversée chez toi, échange les valeurs 1 et 3 ci-dessous.
monitor-sensor --accel | while read -r line; do
    case "$line" in
        *orientation*normal*)    n=0 ;;
        *orientation*left-up*)   n=1 ;;
        *orientation*bottom-up*) n=2 ;;
        *orientation*right-up*)  n=3 ;;
        *) continue ;;
    esac
    echo "$n" > "$RUN/rice-orientation"
    "$HERE/tablet.sh" rotate
done
