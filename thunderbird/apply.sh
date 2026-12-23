#!/usr/bin/env bash
# Puts Thunderbird in the theme colors. Called by scripts/theme.sh; shows up the next time Thunderbird starts.
#   apply.sh [profile folder]     (default: the profile Thunderbird uses)
set -uo pipefail

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ROOT="$HOME/.thunderbird"
[ -f "$ROOT/installs.ini" ] || ROOT="$HOME/.config/thunderbird"
. "$HOME/.local/state/rice/colors.sh"

profile="${1:-}"
if [ -z "$profile" ]; then
    name="$(sed -n 's/^Default=//p' "$ROOT/installs.ini" 2>/dev/null | head -1)"
    [ -n "$name" ] || exit 0          # Thunderbird isn't installed or has never been started
    profile="$ROOT/$name"
fi
[ -d "$profile" ] || exit 0
mkdir -p "$profile/chrome"

vars=":root, :host { --rice-base: #$base; --rice-surface: #$surface; --rice-overlay: #$overlay; --rice-muted: #$muted; --rice-subtle: #$subtle; --rice-text: #$text; --rice-accent: #$accent; --rice-love: #$love; --rice-gold: #$gold; }"
# chrome: the interface; content: the writing area and received mails without colors of their own
for part in chrome content; do
    { cat "$HERE/$part.css"; echo "$vars"; } > "$profile/chrome/rice-$part.css"
    user="$profile/chrome/user${part^}.css"
    # Adds the import at the top, without touching the rest of an existing file
    grep -qs "rice-$part.css" "$user" || { new="@import url(\"rice-$part.css\");"; [ -f "$user" ] && new+=$'\n'"$(cat "$user")"; printf '%s\n' "$new" > "$user"; }
done

# Settings: read userChrome.css, transparent windows, no start page (donation appeal)
for pref in 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);' \
            'user_pref("widget.transparent-windows", true);' \
            'user_pref("mailnews.start_page.enabled", false);'; do
    grep -qsF "$pref" "$profile/user.js" || echo "$pref" >> "$profile/user.js"
done
