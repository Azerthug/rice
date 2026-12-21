#!/usr/bin/env bash
# Cale le fond animé qui bat (SKIPPED A BEAT) sur un pouls.
#
#   heartbeat.sh 72      le cœur bat à 72 BPM (et s'en souvient)
#   heartbeat.sh apply   réapplique le dernier pouls (lancé par wallpaper.sh)
#   heartbeat.sh         affiche le pouls retenu
#
# Ne fait rien si le fond actuel n'a pas de fichier .beat à côté de lui (durée d'un battement
# dans la vidéo, en secondes). La vitesse change en douceur, sans casser la boucle.
# Un fichier .speed à la place fixe la vitesse, sans suivre le pouls (ex. 1 : vitesse d'origine).
set -uo pipefail

STATE="$HOME/.local/state/rice"
SOCK="$XDG_RUNTIME_DIR/rice-mpv.sock"
mkdir -p "$STATE"

case "${1:-}" in
    '')    cat "$STATE/bpm" 2>/dev/null || echo "aucun"; exit 0 ;;
    apply) ;;
    *[!0-9.]*) echo "Usage : $0 BPM | apply" >&2; exit 1 ;;
    *)     printf '%s\n' "$1" > "$STATE/bpm" ;;
esac

file="$(cat "$STATE/wallpaper" 2>/dev/null)"
fixed="$(cat "${file%.*}.speed" 2>/dev/null)"
if [ -z "$fixed" ]; then
    bpm="$(cat "$STATE/bpm" 2>/dev/null)" || exit 0
    beat="$(cat "${file%.*}.beat" 2>/dev/null)" || exit 0
fi

# Une seule transition à la fois : la plus récente gagne
exec 9>"$XDG_RUNTIME_DIR/rice-heartbeat.lock"
flock 9

mpv() { printf '%s\n' "$1" | socat -t 1 - "UNIX-CONNECT:$SOCK" 2>/dev/null; }

# Attend que mpvpaper soit prêt (juste après un changement de fond)
for _ in $(seq 30); do mpv '{"command":["get_property","speed"]}' | grep -q '"error":"success"' && break; sleep 0.1; done

# vitesse = pouls × durée d'un battement dans la vidéo / 60, entre 0,5 et 4
if [ -n "$fixed" ]; then
    target="$fixed"
else
    target="$(awk -v b="$bpm" -v p="$beat" 'BEGIN { s = b * p / 60; if (s < 0.5) s = 0.5; if (s > 4) s = 4; printf "%.4f", s }')"
fi
from="$(mpv '{"command":["get_property","speed"]}' | jq -r '.data // 1' 2>/dev/null)"
for k in $(seq 1 20); do                  # sur 2 secondes, comme un cœur qui accélère
    v="$(awk -v a="${from:-1}" -v b="$target" -v k="$k" 'BEGIN { t = k / 20; t = t * t * (3 - 2 * t); printf "%.4f", a + (b - a) * t }')"
    mpv "{\"command\":[\"set_property\",\"speed\",$v]}" >/dev/null
    sleep 0.1
done
