# Rice language for shell scripts (see i18n.py for how it works).
#   . "$HOME/.config/hypr/lib/i18n.sh"
#   notify-send "$(t "Screenshot copied")"
# The translation table is loaded once, when this file is sourced.
_rice_lang="$(cat "$HOME/.config/rice/lang" 2>/dev/null)"
_rice_table="$(dirname "${BASH_SOURCE[0]}")/${_rice_lang:-en}.json"

t() {
    if [ "${_rice_lang:-en}" = en ] || [ ! -f "$_rice_table" ]; then
        printf '%s' "$1"
    else
        jq -r --arg k "$1" '.[$k] // $k' "$_rice_table" 2>/dev/null || printf '%s' "$1"
    fi
}
