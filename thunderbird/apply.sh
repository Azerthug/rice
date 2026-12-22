#!/usr/bin/env bash
# Met Thunderbird aux couleurs du thème. Appelé par scripts/theme.sh ; visible au prochain lancement de Thunderbird.
#   apply.sh [dossier du profil]     (par défaut : le profil utilisé par Thunderbird)
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ROOT="$HOME/.thunderbird"
[ -f "$ROOT/installs.ini" ] || ROOT="$HOME/.config/thunderbird"
. "$HOME/.local/state/rice/colors.sh"

profile="${1:-}"
if [ -z "$profile" ]; then
    name="$(sed -n 's/^Default=//p' "$ROOT/installs.ini" 2>/dev/null | head -1)"
    [ -n "$name" ] || exit 0          # Thunderbird n'est pas installé ou jamais lancé
    profile="$ROOT/$name"
fi
[ -d "$profile" ] || exit 0
mkdir -p "$profile/chrome"

vars=":root, :host { --rice-base: #$base; --rice-surface: #$surface; --rice-overlay: #$overlay; --rice-muted: #$muted; --rice-subtle: #$subtle; --rice-text: #$text; --rice-accent: #$accent; --rice-love: #$love; --rice-gold: #$gold; }"
# chrome : l'interface ; content : seulement la zone d'écriture (les mails reçus gardent leur mise en page)
for part in chrome content; do
    css="$(cat "$HERE/$part.css")"
    if [ "$part" = content ]; then
        # les variables doivent être dans le même bloc que la page visée
        css="${css/@-moz-document url-prefix(\"about:blank?compose\") \{/@-moz-document url-prefix(\"about:blank?compose\") \{
    $vars}"
    else
        css+=$'\n'"$vars"
    fi
    printf '%s\n' "$css" > "$profile/chrome/rice-$part.css"
    user="$profile/chrome/user${part^}.css"
    # Ajoute l'import en tête, sans toucher au reste d'un fichier déjà présent
    grep -qs "rice-$part.css" "$user" || { new="@import url(\"rice-$part.css\");"; [ -f "$user" ] && new+=$'\n'"$(cat "$user")"; printf '%s\n' "$new" > "$user"; }
done

# Réglages : lire userChrome.css, fenêtres transparentes, pas de page d'accueil (appel aux dons)
for pref in 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);' \
            'user_pref("widget.transparent-windows", true);' \
            'user_pref("mailnews.start_page.enabled", false);'; do
    grep -qsF "$pref" "$profile/user.js" || echo "$pref" >> "$profile/user.js"
done
