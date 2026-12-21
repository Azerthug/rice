#!/usr/bin/env bash
# Met Zen aux couleurs du thème. Appelé par scripts/theme.sh ; visible au prochain lancement de Zen.
#   apply.sh [dossier du profil]     (par défaut : le profil utilisé par Zen)
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ROOT="$HOME/.var/app/app.zen_browser.zen/.zen"
. "$HOME/.local/state/rice/colors.sh"

profile="${1:-}"
if [ -z "$profile" ]; then
    name="$(sed -n 's/^Default=//p' "$ROOT/installs.ini" 2>/dev/null | head -1)"
    [ -n "$name" ] || exit 0          # Zen n'est pas installé ou jamais lancé
    profile="$ROOT/$name"
fi
[ -d "$profile" ] || exit 0
mkdir -p "$profile/chrome"

vars=":root { --rice-base: #$base; --rice-surface: #$surface; --rice-overlay: #$overlay; --rice-text: #$text; --rice-accent: #$accent; }"
for part in chrome content; do
    { cat "$HERE/$part.css"; echo "$vars"; } > "$profile/chrome/rice-$part.css"
    user="$profile/chrome/user${part^}.css"
    # Ajoute l'import en tête, sans toucher au reste d'un fichier déjà présent
    grep -qs "rice-$part.css" "$user" || { new="@import url(\"rice-$part.css\");"; [ -f "$user" ] && new+=$'\n'"$(cat "$user")"; printf '%s\n' "$new" > "$user"; }
done

pref='user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'
grep -qsF "$pref" "$profile/user.js" || echo "$pref" >> "$profile/user.js"
