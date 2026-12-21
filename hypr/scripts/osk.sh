#!/usr/bin/env bash
# Clavier virtuel Squeekboard : osk.sh [show|hide|toggle]   (daemon : le lance sans l'afficher)
# En mode tablette il tourne déjà ; sinon il est lancé à la demande.

if ! command -v squeekboard >/dev/null; then
    notify-send "Clavier virtuel" "Squeekboard n'est pas installé (sudo pacman -S squeekboard)"
    exit 1
fi

if [ "${1:-}" = daemon ]; then
    # Taille : 1 = hauteur d'origine (écrasée sur cet écran)
    gsettings set sm.puri.Squeekboard scale-in-horizontal-screen-orientation 1.5
    gsettings set sm.puri.Squeekboard scale-in-vertical-screen-orientation 1.15
    # Config GTK à part, écrite par theme.sh ; les réglages système (AZERTY) restent partagés
    conf="$HOME/.local/state/rice/osk"
    mkdir -p "$conf"
    [ -e "$conf/dconf" ] || ln -s "${XDG_CONFIG_HOME:-$HOME/.config}/dconf" "$conf/dconf"
    # Superposé aux fenêtres au lieu de les repousser (voir tablet/overlay.c)
    src="$(dirname "$(readlink -f "$0")")/../tablet/overlay.c"
    lib="$conf/overlay.so"
    if [ "$src" -nt "$lib" ]; then
        cc -shared -fPIC -O2 -Wall -o "$lib.tmp" "$src" && mv "$lib.tmp" "$lib"
    fi
    [ -f "$lib" ] && export LD_PRELOAD="$lib"
    XDG_CONFIG_HOME="$conf" GTK_THEME=Adwaita:dark exec squeekboard
fi

osk() { busctl --user "$1" sm.puri.OSK0 /sm/puri/OSK0 sm.puri.OSK0 "${@:2}" 2>/dev/null; }

want="${1:-toggle}"
if [ "$want" = toggle ]; then
    [ "$(osk get-property Visible)" = "b true" ] && want=hide || want=show
fi

if [ "$want" = hide ]; then
    osk call SetVisible b false
else
    if ! osk get-property Visible >/dev/null; then
        setsid -f "$0" daemon >/dev/null 2>&1 </dev/null
        for _ in $(seq 40); do osk get-property Visible >/dev/null && break; sleep 0.1; done
    fi
    osk call SetVisible b true
fi
