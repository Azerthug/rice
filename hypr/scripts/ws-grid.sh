#!/usr/bin/env bash
# Navigation dans la grille 3x3 d'espaces de travail.
#
#   1 2 3         droite = +1    gauche = -1
#   4 5 6         haut   = -3    bas    = +3
#   7 8 9
#
# Usage : ws-grid.sh go|move left|right|up|down
#   go   : aller à l'espace voisin
#   move : envoyer la fenêtre active sur l'espace voisin et l'y suivre
#
# On s'arrête aux bords (pas de retour à la ligne : 9 + 1 ne fait rien).

mode="${1:-}"
dir="${2:-}"

case "$dir" in
    right) delta=1 ;;
    left)  delta=-1 ;;
    up)    delta=-3 ;;
    down)  delta=3 ;;
    *) echo "Usage: $0 go|move left|right|up|down" >&2; exit 1 ;;
esac

cur="$(hyprctl activeworkspace -j | jq -r '.id')"
case "$cur" in
    ''|null|*[!0-9]*) cur=1 ;;   # espace spécial ou inconnu : on repart de 1
esac

new=$(( cur + delta ))
if [ "$new" -lt 1 ] || [ "$new" -gt 9 ]; then
    exit 0
fi

goto() {
    hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $1 }))" >/dev/null 2>&1 \
        || hyprctl dispatch workspace "$1" >/dev/null 2>&1
}

moveto() {
    hyprctl eval "hl.dispatch(hl.dsp.window.move({ workspace = $1 }))" >/dev/null 2>&1 \
        || hyprctl dispatch movetoworkspacesilent "$1" >/dev/null 2>&1
}

case "$mode" in
    go)   goto "$new" ;;
    move) moveto "$new"; goto "$new" ;;
    *) echo "Usage: $0 go|move left|right|up|down" >&2; exit 1 ;;
esac
