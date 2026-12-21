#!/usr/bin/env bash
# Mode tablette : une fenêtre à la fois, barre tactile, gestes, clavier virtuel, rotation.
#
#   tablet.sh on|off|toggle
#   tablet.sh sync        relance l'interface si le mode est actif (démarrage)
#   tablet.sh rotate      applique l'orientation du capteur (si mode actif et non verrouillée)
#
# Lancé automatiquement quand l'écran est replié ou déplié (voir hyprland.lua).
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
RUN="${XDG_RUNTIME_DIR:-/tmp}"
ON="$RUN/rice-tablet"

exec 9>"$RUN/rice-tablet.lock"
flock 9

stop() {  # nom du fichier pid, texte attendu dans la commande
    local pid; pid="$(cat "$RUN/$1.pid" 2>/dev/null)"
    if [ -n "$pid" ] && tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null | grep -q "$2"; then kill "$pid"; fi
    rm -f "$RUN/$1.pid"
}

start() {  # nom du fichier pid, texte attendu, commande…
    local name="$1" match="$2"; shift 2
    stop "$name" "$match"
    setsid "$@" 9>&- </dev/null >"$RUN/$name.log" 2>&1 &
    echo $! > "$RUN/$name.pid"
}

rotate() {
    [ -e "$ON" ] && [ ! -e "$RUN/rotate.lock" ] || return 0
    local want; want="$(cat "$RUN/rice-orientation" 2>/dev/null)"
    case "$want" in [0-3]) ;; *) return 0 ;; esac
    [ "$want" = "$(cat "$RUN/rice-rotation" 2>/dev/null)" ] && return 0
    echo "$want" > "$RUN/rice-rotation"
    hyprctl eval "rice_rotate($want)" >/dev/null
}

ui() {
    start rice-tablet-shell tablet/shell.py python3 "$HERE/../tablet/shell.py"
    command -v squeekboard >/dev/null && start rice-osk 'squeekboard\|osk.sh daemon' "$HERE/osk.sh" daemon
}

on() {
    touch "$ON"
    echo 0 > "$RUN/rice-rotation"
    hyprctl reload >/dev/null
    ui
    rotate
}

off() {
    rm -f "$ON" "$RUN/rice-rotation" "$RUN/rice-stylus"
    stop rice-tablet-shell tablet/shell.py
    stop rice-osk 'squeekboard\|osk.sh daemon'
    hyprctl reload >/dev/null      # remet les réglages PC, l'orientation normale et le tactile
}

case "${1:-}" in
    on)     [ -e "$ON" ] || on ;;
    off)    [ ! -e "$ON" ] || off ;;
    toggle) if [ -e "$ON" ]; then off; else on; fi ;;
    sync)   [ ! -e "$ON" ] || ui ;;
    rotate) rotate ;;
    *) echo "Usage : $0 on|off|toggle|sync|rotate" >&2; exit 1 ;;
esac
