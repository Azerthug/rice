#!/usr/bin/env bash
# Applies the colors to the whole rice (Hyprland, Waybar, kitty, fuzzel, mako, hyprlock, rofi).
#
#   theme.sh auto        colors taken from the wallpaper (change with it)
#   theme.sh bubblegum   fixed palette, matching the Framework 12 Bubblegum
#   theme.sh apply       applies the chosen theme again
#
# The color files are written to ~/.local/state/rice: don't edit them by hand.
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"

STATE="$HOME/.local/state/rice"
mkdir -p "$STATE"

exec 8>"$STATE/theme.lock"
flock 8

want="${1:-apply}"
[ "$want" = apply ] && want="$(cat "$STATE/theme" 2>/dev/null || echo auto)"

# Colors shared by both themes (terminal, battery states…)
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
            notify-send "$(t "Theme")" "$(t "Could not extract the colors from the wallpaper")"
            exit 1
        fi ;;
    *) echo "Usage : $0 auto|bubblegum|apply" >&2; exit 1 ;;
esac

# ── Color files ──────────────────────────────────
cat > "$STATE/colors.sh" <<EOF
base=$base surface=$surface overlay=$overlay muted=$muted subtle=$subtle
text=$text accent=$accent accent2=$accent2 love=$love gold=$gold cyan=$cyan
EOF

cat > "$STATE/colors.lua" <<EOF
return { accent = "rgba(${accent}ff)", accent2 = "rgba(${accent2}ff)", inactive = "rgba(${overlay}ff)" }
EOF

# Replaced in one go (mv): Waybar reloads as soon as the file changes and must
# never read it half-written, or it loses all its style.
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
# cells painted exactly in the background color stay transparent (see kitty/rice.bash)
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
\$password = $(t "Password…")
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

# GTK config for Squeekboard only (see osk.sh), so other apps are untouched
mkdir -p "$STATE/osk/gtk-3.0"
cat > "$STATE/osk/gtk-3.0/gtk.css" <<EOF
/* No background strip: each key is an island, like in Waybar */
window, sq_view { background-color: transparent; color: #$text; }
sq_view sq_button { background: #$overlay; color: #$text; border: none; border-radius: 12px; margin: 3px; }
sq_view sq_button.change-view, sq_view sq_button.change-view-2, sq_view sq_button.change-view-3,
sq_view sq_button.altline, sq_view sq_button.special, sq_view sq_button.special-2,
sq_view sq_button.special-3, sq_view sq_button.wide { background: #$surface; border: none; }
sq_view sq_button:active, sq_view sq_button.latched, sq_view sq_button.locked { background: #$accent2; color: #$base; }
sq_view #Return { background: #$accent; color: #$base; }
EOF

# GTK4 apps (Files…): the style is in gtk/style.css, the colors here.
# An app that is already open keeps the old colors until it is opened again.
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
[ -e "$gtk4" ] || ln -sf "$STATE/gtk4.css" "$gtk4"      # doesn't replace a style that is already there

# Folders in the theme color: Adwaita's, with their five blues replaced.
# The name contains the color, so that open apps notice the change.
mix() {  # color1 color2 share of the first one (%)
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
Comment=Folders in the rice colors (generated by theme.sh)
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
    for old in "$icons"/Rice-??????; do      # old colors
        [ "$old" = "$icons/$name" ] || [ ! -f "$old/index.theme" ] || rm -r "$old"
    done
fi

"$DOTS/zen/apply.sh"      # browser: colors show up the next time it starts
"$DOTS/thunderbird/apply.sh"      # mail: colors show up the next time it starts

echo "$want" > "$STATE/theme"

# ── Live update ──────────────────────────────────
# (eval rather than reload, so the screen rotation isn't undone)
"$DOTS/hypr/scripts/app-icons.py" >/dev/null   # launcher icons recolored

# Waybar reloads its style by itself; fuzzel, rofi and hyprlock read the colors when they start.
if [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then
    hyprctl eval "hl.config({ general = { col = {
        active_border = { colors = { \"rgba(${accent}ff)\", \"rgba(${accent2}ff)\" }, angle = 45 },
        inactive_border = \"rgba(${overlay}ff)\" } } })" >/dev/null
fi
pkill -USR1 -x kitty
makoctl reload >/dev/null 2>&1
exit 0
