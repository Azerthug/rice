#!/usr/bin/env bash
# Affiche la grille 3x3 d'espaces de travail dans Waybar (module custom/wsgrid).
# Tourne en continu : écrit une ligne JSON à chaque changement signalé par Hyprland.
#
#   ■ espace actif    ● espace avec des fenêtres    ○ espace vide
#
# Nécessite : jq, socat.

SOCK="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"

# Couleurs du thème (écrites par theme.sh), relues à chaque affichage
COLORS="$HOME/.local/state/rice/colors.sh"

render() {
    local active occupied text row col id cell line
    local accent=ffbddb accent2=cdb9f5 muted=8f7485
    [ -f "$COLORS" ] && . "$COLORS"
    local C_ACTIVE="#$accent" C_BUSY="#$accent2" C_EMPTY="#$muted"
    active="$(hyprctl activeworkspace -j | jq -r '.id')"
    occupied=" $(hyprctl workspaces -j | jq -r '.[] | select(.windows > 0) | .id' | tr '\n' ' ') "

    text=""
    for row in 1 4 7; do          # ligne du haut = 1 2 3
        line=""
        for col in 0 1 2; do
            id=$(( row + col ))
            if [ "$id" = "$active" ]; then
                cell="<span foreground='$C_ACTIVE'>■</span>"
            elif [[ "$occupied" == *" $id "* ]]; then
                cell="<span foreground='$C_BUSY'>●</span>"
            else
                cell="<span foreground='$C_EMPTY'>○</span>"
            fi
            line+="$cell "
        done
        text+="${line% }"$'\n'
    done
    text="${text%$'\n'}"

    jq -cn --arg text "$text" --arg tip "Espace $active" '{text: $text, tooltip: $tip}'
}

render

socat -U - "UNIX-CONNECT:$SOCK" | while read -r line; do
    case "$line" in
        workspace\>\>*|workspacev2\>\>*|openwindow\>\>*|closewindow\>\>*|movewindow\>\>*|focusedmon\>\>*)
            render ;;
    esac
done
