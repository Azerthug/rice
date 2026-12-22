#!/usr/bin/env bash
# Applique les couleurs à tout le rice (Hyprland, Waybar, kitty, fuzzel, mako, hyprlock, rofi).
#
#   theme.sh auto        couleurs tirées du fond d'écran (change avec lui)
#   theme.sh bubblegum   palette fixe, assortie au Framework 12 Bubblegum
#   theme.sh apply       réapplique le thème choisi
#
# Les fichiers de couleurs sont écrits dans ~/.local/state/rice : ne pas les modifier à la main.
set -uo pipefail

STATE="$HOME/.local/state/rice"
mkdir -p "$STATE"

exec 8>"$STATE/theme.lock"
flock 8

want="${1:-apply}"
[ "$want" = apply ] && want="$(cat "$STATE/theme" 2>/dev/null || echo auto)"

# Couleurs communes aux deux thèmes (terminal, états de la batterie…)
green="a9d8b0"; gold="ffd8a0"; blue="a3c4f3"; cyan="a8dcec"

case "$want" in
    bubblegum)
        base="1d161b"; surface="271d24"; overlay="3f2e39"; muted="8f7485"; subtle="c2a3b5"
        text="fbeaf2"; accent="ffbddb"; accent2="cdb9f5"; love="ff7a9c" ;;
    auto)
        json="$(matugen image "$STATE/current.png" -t scheme-vibrant -m dark -j hex \
            --dry-run --source-color-index 0 </dev/null 2>/dev/null)"
        read -r base surface overlay muted subtle text accent accent2 love < <(
            jq -r '.colors | [.surface, .surface_container, .surface_container_highest, .outline,
                .on_surface_variant, .on_surface, .primary, .tertiary, .error]
                | map(.dark.color | ltrimstr("#")) | join(" ")' <<<"$json" 2>/dev/null)
        if [ -z "${love:-}" ]; then
            notify-send "Thème" "Impossible d'extraire les couleurs du fond d'écran"
            exit 1
        fi ;;
    *) echo "Usage : $0 auto|bubblegum|apply" >&2; exit 1 ;;
esac

# ── Fichiers de couleurs ─────────────────────────
cat > "$STATE/colors.sh" <<EOF
base=$base surface=$surface overlay=$overlay muted=$muted subtle=$subtle
text=$text accent=$accent accent2=$accent2 love=$love gold=$gold cyan=$cyan
EOF

cat > "$STATE/colors.lua" <<EOF
return { accent = "rgba(${accent}ff)", accent2 = "rgba(${accent2}ff)", inactive = "rgba(${overlay}ff)" }
EOF

# Remplacé d'un coup (mv) : Waybar recharge dès que le fichier change et ne doit
# jamais le lire à moitié écrit, sinon elle perd tout son style.
cat > "$STATE/waybar.css.tmp" <<EOF
@define-color base    #$base;
@define-color surface #$surface;
@define-color overlay #$overlay;
@define-color muted   #$muted;
@define-color subtle  #$subtle;
@define-color text    #$text;
@define-color accent  #$accent;
@define-color accent2 #$accent2;
@define-color love    #$love;
@define-color gold    #$gold;
EOF
mv "$STATE/waybar.css.tmp" "$STATE/waybar.css"

cat > "$STATE/kitty.conf" <<EOF
foreground #$text
background #$base
# les cases peintes exactement de la couleur du fond restent transparentes (voir kitty/rice.bash)
transparent_background_colors #$base@0.92
selection_foreground #$text
selection_background #$overlay
cursor #$accent
cursor_text_color #$base
url_color #$accent
color0 #$overlay
color8 #$muted
color1 #$love
color9 #$love
color2 #$green
color10 #$green
color3 #$gold
color11 #$gold
color4 #$blue
color12 #$blue
color5 #$accent
color13 #$accent
color6 #$cyan
color14 #$cyan
color7 #$text
color15 #$text
EOF

cat > "$STATE/fuzzel.ini" <<EOF
[colors]
background=${base}f2
text=${text}ff
prompt=${accent}ff
placeholder=${muted}ff
input=${text}ff
match=${accent2}ff
selection=${overlay}ff
selection-text=${text}ff
selection-match=${accent2}ff
border=${accent}ff
EOF

cat > "$STATE/mako" <<EOF
background-color=#${surface}f2
text-color=#$text
border-color=#$accent

[urgency=low]
border-color=#$muted

[urgency=critical]
border-color=#$love
EOF

cat > "$STATE/hyprlock.conf" <<EOF
\$text = rgba(${text}ff)
\$subtle = rgba(${subtle}ff)
\$accent = rgba(${accent}ff)
\$surface = rgba(${surface}ff)
EOF

cat > "$STATE/rofi.rasi" <<EOF
* {
    base: #${base}f5;
    surface: #$surface;
    overlay: #$overlay;
    subtle: #$subtle;
    text: #$text;
    accent: #$accent;
}
element-text { highlight: bold #$accent2; }
EOF

# Config GTK réservée à Squeekboard (voir osk.sh), pour ne pas toucher aux autres applis
mkdir -p "$STATE/osk/gtk-3.0"
cat > "$STATE/osk/gtk-3.0/gtk.css" <<EOF
/* Pas de bande de fond : chaque touche est un îlot, comme dans Waybar */
window, sq_view { background-color: transparent; color: #$text; }
sq_view sq_button { background: #$overlay; color: #$text; border: none; border-radius: 12px; margin: 3px; }
sq_view sq_button.change-view, sq_view sq_button.change-view-2, sq_view sq_button.change-view-3,
sq_view sq_button.altline, sq_view sq_button.special, sq_view sq_button.special-2,
sq_view sq_button.special-3, sq_view sq_button.wide { background: #$surface; border: none; }
sq_view sq_button:active, sq_view sq_button.latched, sq_view sq_button.locked { background: #$accent2; color: #$base; }
sq_view #Return { background: #$accent; color: #$base; }
EOF

# Applis GTK4 (Fichiers…) : le style est dans gtk/style.css, les couleurs ici.
# Une appli déjà ouverte garde les anciennes couleurs jusqu'à sa prochaine ouverture.
DOTS="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
{
    cat "$DOTS/gtk/style.css"
    cat <<EOF

:root {
    --rice-base: #$base; --rice-surface: #$surface; --rice-accent: #$accent;
    --accent-bg-color: #$accent; --accent-fg-color: #$base; --accent-color: #$accent;
    --destructive-bg-color: #$love; --destructive-fg-color: #$base; --destructive-color: #$love;
    --error-bg-color: #$love; --error-fg-color: #$base; --error-color: #$love;
    --window-bg-color: #$base; --window-fg-color: #$text;
    --view-bg-color: #$base; --view-fg-color: #$text;
    --headerbar-bg-color: #$base; --headerbar-fg-color: #$text; --headerbar-backdrop-color: #$base;
    --sidebar-bg-color: #$surface; --sidebar-fg-color: #$text; --sidebar-backdrop-color: #$surface;
    --secondary-sidebar-bg-color: #$surface; --secondary-sidebar-fg-color: #$text;
    --secondary-sidebar-backdrop-color: #$surface;
    --card-bg-color: #$surface; --card-fg-color: #$text;
    --dialog-bg-color: #$surface; --dialog-fg-color: #$text;
    --popover-bg-color: #$surface; --popover-fg-color: #$text;
}
EOF
} > "$STATE/gtk4.css"
gtk4="$HOME/.config/gtk-4.0/gtk.css"
mkdir -p "${gtk4%/*}"
[ -e "$gtk4" ] || ln -sf "$STATE/gtk4.css" "$gtk4"      # ne remplace pas un style déjà présent

# Dossiers à la couleur du thème : ceux d'Adwaita, avec leurs cinq bleus remplacés.
# Le nom contient la couleur, pour que les applis ouvertes voient le changement.
mix() {  # couleur1 couleur2 part de la première (%)
    local i out="#"
    for i in 0 2 4; do
        out+="$(printf %02x $(( (0x${1:i:2} * $3 + 0x${2:i:2} * (100 - $3)) / 100 )))"
    done
    echo "$out"
}
icons="$HOME/.local/share/icons"
places=/usr/share/icons/Adwaita/scalable/places
if [ -d "$places" ]; then
    name="Rice-$accent"
    if [ ! -f "$icons/$name/index.theme" ]; then
        mkdir -p "$icons/$name/scalable/places"
        front="$(mix "$accent" "$base" 88)" edge="$(mix "$accent" "$base" 72)" back="$(mix "$accent" "$base" 52)"
        shine="$(mix "$accent" ffffff 60)"
        for f in "$places"/folder*.svg "$places"/user-{home,desktop,bookmarks}.svg; do
            [ -f "$f" ] || continue
            sed -e "s/#a4caee/$front/gI" -e "s/#62a0ea/$edge/gI" -e "s/#438de6/$back/gI" \
                -e "s/#afd4ff/$shine/gI" -e "s/#c0d5ea/$shine/gI" "$f" > "$icons/$name/scalable/places/${f##*/}"
        done
        cat > "$icons/$name/index.theme" <<EOF
[Icon Theme]
Name=$name
Comment=Dossiers aux couleurs du rice (généré par theme.sh)
Inherits=Adwaita,hicolor
Directories=scalable/places

[scalable/places]
Context=Places
Type=Scalable
Size=128
MinSize=8
MaxSize=512
EOF
    fi
    gsettings set org.gnome.desktop.interface icon-theme "$name" 2>/dev/null
    for old in "$icons"/Rice-??????; do      # anciennes couleurs
        [ "$old" = "$icons/$name" ] || [ ! -f "$old/index.theme" ] || rm -r "$old"
    done
fi

"$DOTS/zen/apply.sh"      # navigateur : couleurs visibles à son prochain lancement
"$DOTS/thunderbird/apply.sh"      # mails : couleurs visibles à son prochain lancement

echo "$want" > "$STATE/theme"

# ── Application en direct ────────────────────────
# (eval plutôt que reload, pour ne pas annuler la rotation de l'écran)
"$DOTS/hypr/scripts/app-icons.py" >/dev/null   # icônes du lanceur recolorées

# Waybar recharge son style tout seul ; fuzzel, rofi et hyprlock lisent les couleurs au lancement.
if [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then
    hyprctl eval "hl.config({ general = { col = {
        active_border = { colors = { \"rgba(${accent}ff)\", \"rgba(${accent2}ff)\" }, angle = 45 },
        inactive_border = \"rgba(${overlay}ff)\" } } })" >/dev/null
fi
pkill -USR1 -x kitty
makoctl reload >/dev/null 2>&1
exit 0
