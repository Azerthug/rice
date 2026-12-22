#!/usr/bin/env bash
# Lance Waybar et ne l'affiche que quand il faut. Elle ne prend aucune place à l'écran.
#
#   • rien à l'écran en temps normal
#   • changement d'espace : la grille et le nom de la fenêtre, un court instant (mini.jsonc)
#   • curseur au bord haut, ou lanceur ouvert : la barre entière (mini.jsonc + full.jsonc)
#
# Usage :
#   waybar-autohide.sh        lance les barres et la surveillance (démarré par Hyprland)
#   waybar-autohide.sh pin    épingle / désépingle la barre entière
#
# Nécessite : socat. Les configs Waybar utilisent "on-sigusr1": "show", "on-sigusr2": "hide".

RUN="${XDG_RUNTIME_DIR:-/tmp}"
PIN="$RUN/waybar-pin"

if [ "${1:-}" = "pin" ]; then
    if [ -e "$PIN" ]; then
        rm -f "$PIN"
        notify-send -t 1500 "Barre" "Auto-masquage activé"
    else
        touch "$PIN"
        notify-send -t 1500 "Barre" "Barre épinglée"
    fi
    exit 0
fi

# Une seule instance à la fois
exec 9>"$RUN/waybar-autohide.lock"
flock -n 9 || exit 0

EDGE="${EDGE:-1}"              # le curseur doit être à y <= EDGE pour montrer la barre
ZONE="${ZONE:-56}"             # tant que y <= ZONE, elle reste (hauteur + marge)
GRACE_MS="${GRACE_MS:-600}"    # délai avant de masquer quand le curseur s'éloigne
REVEAL_MS="${REVEAL_MS:-1500}" # durée d'affichage de la grille après un changement d'espace
TICK="${TICK:-0.15}"           # fréquence de surveillance (secondes)

declare -A pid shown asserted

launch() {
    waybar -c "$HOME/.config/waybar/$1.jsonc" 9>&- >/dev/null 2>&1 &
    pid[$1]=$!
    shown[$1]=0
    asserted[$1]=0
}

# Un signal reçu avant que Waybar soit prête la tuerait : on vérifie qu'elle les gère
ready() {
    local key value
    while read -r key value; do
        [ "$key" = SigCgt: ] && { (( 16#$value & 0x200 )); return; }
    done 2>/dev/null <"/proc/${pid[$1]}/status"
    return 1
}

# Montre (1) ou cache (0) une barre ; l'ordre est répété toutes les 3 s par sécurité
set_bar() {
    kill -0 "${pid[$1]}" 2>/dev/null || { sleep 1; launch "$1"; }
    [ "$2" != "${shown[$1]}" ] || [ $(( now - asserted[$1] )) -gt 3000 ] || return
    ready "$1" || return
    if [ "$2" = 1 ]; then kill -USR1 "${pid[$1]}"; else kill -USR2 "${pid[$1]}"; fi
    shown[$1]=$2
    asserted[$1]=$now
}

launch mini
launch full
exec {events}< <(exec 9>&-; exec socat -U - "UNIX-CONNECT:$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock")
socat_pid=$!
trap 'kill "${pid[@]}" "$socat_pid" 2>/dev/null' EXIT
trap 'exit 0' TERM INT

full=0
hide_at=0
reveal_until=0

while true; do
    # Attend un événement de Hyprland, au plus TICK secondes, puis lit ceux qui suivent
    moved=0
    wait_for="$TICK"
    while true; do
        read -r -t "$wait_for" -u "$events" line
        rc=$?
        [ $rc -eq 0 ] || break
        case "$line" in "workspacev2>>"*) moved=1 ;; esac
        wait_for=0.005
    done
    [ $rc -gt 128 ] || exit 0          # Hyprland s'est arrêté

    t="${EPOCHREALTIME/[.,]/}"
    now=$(( t / 1000 ))
    [ $moved = 1 ] && reveal_until=$(( now + REVEAL_MS ))

    pos="$(hyprctl cursorpos 2>/dev/null)"      # « x, y »
    y="${pos##*, }"
    y="${y%%.*}"
    case "$y" in ''|*[!0-9-]*) y=9999 ;; esac

    if [ -e "$PIN" ]; then
        full=1
    elif [ "$y" -le "$EDGE" ] || { [ $full = 1 ] && [ "$y" -le "$ZONE" ]; } || pidof -q fuzzel rofi; then
        full=1; hide_at=$(( now + GRACE_MS ))
    elif [ "$now" -ge "$hide_at" ]; then
        full=0
    fi

    mini=$full
    [ "$now" -lt "$reveal_until" ] && mini=1
    set_bar mini $mini
    set_bar full $full
done
