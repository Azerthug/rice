#!/usr/bin/env bash
# Shows the 3x3 workspace grid in Waybar (module custom/wsgrid).
# Runs all the time: writes a JSON line on each change reported by Hyprland.
#
#   ■ active workspace    ● workspace with windows    ○ empty workspace
#
# Needs: jq, socat.

. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"
SOCK="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"

# Theme colors (written by theme.sh), read again each time
COLORS="$HOME/.local/state/rice/colors.sh"

render() {
    local active occupied text row col id cell line
    local accent=ffbddb accent2=cdb9f5 muted=8f7485
    [ -f "$COLORS" ] && . "$COLORS"
    local C_ACTIVE="#$accent" C_BUSY="#$accent2" C_EMPTY="#$muted"
    active="$(hyprctl activeworkspace -j | jq -r '.id')"
    occupied=" $(hyprctl workspaces -j | jq -r '.[] | select(.windows > 0) | .id' | tr '\n' ' ') "

    text=""
    for row in 1 4 7; do          # top row = 1 2 3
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

    # written by bash itself: unlike jq, it reports when nobody reads anymore (Waybar stopped)
    printf '%s\n' "$(jq -cn --arg text "$text" --arg tip "$(t "Workspace") $active" '{text: $text, tooltip: $tip}')"
}

render || exit 0

# When Waybar stops, writing fails: stop too, socat included (otherwise both would stay forever)
while read -r line; do
    case "$line" in
        workspace\>\>*|workspacev2\>\>*|openwindow\>\>*|closewindow\>\>*|movewindow\>\>*|focusedmon\>\>*)
            render || break ;;
    esac
done < <(exec socat -U - "UNIX-CONNECT:$SOCK")
kill $! 2>/dev/null
