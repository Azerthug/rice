#!/usr/bin/env bash
# Change le fond d'écran (image ou vidéo).
#
#   wallpaper.sh set FICHIER   affiche ce fichier et s'en souvient
#   wallpaper.sh restore       remet le dernier fond (lancé au démarrage)
#
# Avec « set », le nouveau fond s'ouvre en bulle depuis le curseur (transition/bulle.c).
# RICE_NO_TRANSITION=1 pour changer sans transition.
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
STATE="$HOME/.local/state/rice"
PIDFILE="$XDG_RUNTIME_DIR/rice-wallpaper.pid"
DEFAULT="$HERE/../wallpaper.png"
mkdir -p "$STATE"

fail() { notify-send "Fond d'écran" "$1"; echo "$1" >&2; exit 1; }

# Un seul changement à la fois
exec 9>"$XDG_RUNTIME_DIR/rice-wallpaper.lock"
flock 9

case "${1:-}" in
    set)     file="$(readlink -f "${2:-}")" ;;
    restore) file="$(cat "$STATE/wallpaper" 2>/dev/null)"; [ -f "$file" ] || file="$(readlink -f "$DEFAULT")" ;;
    *) echo "Usage : $0 set FICHIER | restore" >&2; exit 1 ;;
esac
[ -f "$file" ] || fail "Fichier introuvable : $file"

case "${file,,}" in
    *.mp4|*.webm|*.mkv|*.mov|*.gif) video=1 ;;
    *) video=0 ;;
esac

raw="$XDG_RUNTIME_DIR/rice-transition.rgba"
# Image de la bulle, préparée en parallèle (première image si c'est une vidéo, par elle que la vidéo démarre)
prep=""
if [ "$1" = set ] && [ -z "${RICE_NO_TRANSITION:-}" ]; then
    if [ "$video" = 1 ]; then
        ffmpeg -v error -i "file:$file" -frames:v 1 -f image2pipe -c:v png - 9>&- </dev/null
    else
        cat "$file"
    fi 2>/dev/null | magick - -auto-orient -resize '1920x1200^>' -depth 8 -print '%w %h' "rgba:$raw" >"$raw.size" 2>/dev/null 9>&- &
    prep=$!
fi

# Image fixe de référence : fond statique, écran de verrouillage et couleurs du thème auto
tmp="$(mktemp --suffix=.png)"
trap 'rm -f "$tmp" "$raw" "$raw.size"' EXIT
if [ "$video" = 1 ]; then
    half="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "file:$file" | awk '{print $1 / 2}')"
    ffmpeg -v error -y -ss "${half:-0}" -i "file:$file" -frames:v 1 "$tmp" 9>&- </dev/null
else
    magick - -auto-orient -resize '1920x1200^>' -define png:compression-level=1 "png:$tmp" <"$file"
fi
[ -s "$tmp" ] || fail "Fichier illisible : $(basename "$file")"
cp "$tmp" "$STATE/current.png"

# Thème auto : les couleurs suivent le fond (avant la transition, pour la teinter)
if [ "$(cat "$STATE/theme" 2>/dev/null || echo auto)" = auto ] || [ ! -f "$STATE/colors.sh" ]; then
    "$HERE/theme.sh" apply 9>&-
fi

# ── Transition : le nouveau fond s'ouvre en bulle depuis le curseur ──
bubble=0
if [ -n "$prep" ] && bin="$("$HERE/../transition/build.sh" 2>/dev/null)"; then
    wait "$prep"
    size="$(cat "$raw.size" 2>/dev/null)"
    # Écran et position du curseur, en fraction de la taille de l'écran
    at="$(hyprctl -j monitors | jq -r --arg c "$(hyprctl cursorpos)" '
        ($c | split(", ") | map(tonumber)) as [$x, $y] | .[] | select(.focused)
        | .scale as $s | (if .transform % 2 == 1 then [.height, .width] else [.width, .height] end | map(. / $s)) as [$w, $h]
        | "\(.name) \(($x - .x) / $w) \(($y - .y) / $h)"' 2>/dev/null)"
    # Reflet aux couleurs du thème
    accent="$(. "$STATE/colors.sh" 2>/dev/null; echo "${accent:-ffbddb}")"
    rgb="$((16#${accent:0:2})) $((16#${accent:2:2})) $((16#${accent:4:2}))"
    if [ -n "$size" ]; then
        # shellcheck disable=SC2086
        coproc BUBBLE { exec 9>&-; exec "$bin" "$raw" $size $rgb $at; }
        # Attend que la bulle recouvre l'écran (l'ancien fond peut alors être remplacé)
        read -r -t 5 -u "${BUBBLE[0]}" _ && bubble=1
    fi
fi

# On affiche le nouveau fond avant de fermer l'ancien, pour éviter un écran noir
old="$(cat "$PIDFILE" 2>/dev/null)"
if [ "$video" = 1 ] && command -v mpvpaper >/dev/null; then
    # -p : pause quand le fond est caché (batterie)
    setsid mpvpaper -p -o "no-audio loop-file=inf hwdec=auto profile=fast panscan=1.0 input-ipc-server=$XDG_RUNTIME_DIR/rice-mpv.sock" '*' "$file" 9>&- </dev/null >/dev/null 2>&1 &
else
    setsid hyprpaper 9>&- </dev/null >/dev/null 2>&1 &
fi
new=$!

shown=0
for _ in $(seq 50); do
    kill -0 "$new" 2>/dev/null || break
    if hyprctl layers -j | jq -e --argjson p "$new" 'any(.. | objects; .pid? == $p)' >/dev/null; then
        shown=1; break
    fi
    sleep 0.1
done
if [ "$shown" = 0 ]; then
    kill "$new" 2>/dev/null
    [ -n "${BUBBLE_PID:-}" ] && kill "$BUBBLE_PID" 2>/dev/null
    fail "Impossible d'afficher $(basename "$file")"
fi
sleep 0.4    # le temps de dessiner la première image
echo "$new" > "$PIDFILE"
if [ -n "$old" ] && [ "$old" != "$new" ]; then
    case "$(cat "/proc/$old/comm" 2>/dev/null)" in mpvpaper|hyprpaper) kill "$old" ;; esac
fi
echo "$file" > "$STATE/wallpaper"

# Fond qui bat (fichier .beat à côté de la vidéo) : au rythme du dernier pouls connu
[ "$video" = 1 ] && "$HERE/heartbeat.sh" apply 9>&- &

# Le vrai fond est en place : la bulle peut s'effacer
if [ -n "${BUBBLE_PID:-}" ]; then
    pid="$BUBBLE_PID"
    eval "exec ${BUBBLE[1]}>&-"
    wait "$pid" 2>/dev/null
fi
