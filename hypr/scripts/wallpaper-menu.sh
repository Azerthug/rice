#!/usr/bin/env bash
# Wallpaper and theme menu (SUPER + W), with rofi.
# To add a wallpaper: drop it in ~/Pictures/Wallpapers/static or animated.

SELF="$(readlink -f "$0")"
HERE="$(dirname "$SELF")"
DIR="$HOME/Pictures/Wallpapers"
STATE="$HOME/.local/state/rice"
THUMBS="$HOME/.cache/rice/thumbs"
mkdir -p "$DIR/static" "$DIR/animated" "$THUMBS" "$STATE"

. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"
row() {  # name, icon, info, active
    printf '%s\0icon\x1f%s\x1finfo\x1f%s\x1factive\x1f%s\n' "$1" "$2" "$3" "$4"
}

thumb_path() { echo "$THUMBS/$(printf '%s' "$1$(stat -c %Y%s "$1")" | md5sum | cut -d' ' -f1).png"; }

make_thumb() {
    local out tmp half; out="$(thumb_path "$1")"
    [ -f "$out" ] && return
    tmp="$(mktemp -p "$THUMBS" --suffix=.tmp)"
    case "${1,,}" in
        *.mp4|*.webm|*.mkv|*.mov|*.gif)
            half="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "file:$1" | awk '{print $1 / 2}')"
            ffmpeg -v error -ss "${half:-0}" -i "file:$1" -frames:v 1 -f image2pipe -c:v png - </dev/null ;;
        *) cat "$1" ;;
    esac 2>/dev/null | magick - -auto-orient -thumbnail '400x400^' -gravity center -extent 400x400 "png:$tmp" 2>/dev/null
    if [ -s "$tmp" ]; then mv "$tmp" "$out"; else rm -f "$tmp"; fi
}

list_files() {
    local f name current files=()
    current="$(cat "$STATE/wallpaper" 2>/dev/null)"
    mapfile -d '' -t files < <(find -L "$DIR/$1" -maxdepth 1 -type f -regextype posix-extended \
        -iregex ".*\.($2)" ! -name $'*\n*' -print0 | sort -z)
    if [ "${#files[@]}" = 0 ]; then
        printf '%s ~/Pictures/Wallpapers/%s\0nonselectable\x1ftrue\n' "$(t "Empty: drop files in")" "$1"
        return
    fi
    printf '%s\0' "${files[@]}" | xargs -0 -n1 -P4 "$SELF" --thumb
    for f in "${files[@]}"; do
        name="$(basename "$f")"
        row "${name%.*}" "$(thumb_path "$f")" "$f" "$([ "$(readlink -f "$f")" = "$current" ] && echo true || echo false)"
    done
}

list_themes() {
    local theme; theme="$(cat "$STATE/theme" 2>/dev/null || echo auto)"
    [ -f "$THUMBS/bubblegum.png" ] ||
        magick -size 400x400 gradient:'#ffbddb-#cdb9f5' "png:$THUMBS/bubblegum.png"
    local auto="$THUMBS/bubblegum.png"
    [ -f "$STATE/wallpaper" ] && auto="$(thumb_path "$(cat "$STATE/wallpaper")")"
    [ -f "$auto" ] || make_thumb "$(cat "$STATE/wallpaper")"
    row "Auto" "$auto" auto "$([ "$theme" = auto ] && echo true || echo false)"
    row "Bubblegum" "$THUMBS/bubblegum.png" bubblegum "$([ "$theme" = bubblegum ] && echo true || echo false)"
}

[ "${1:-}" = --thumb ] && { make_thumb "$2"; exit 0; }

# Run normally: open the menu. Run by rofi (ROFI_RETV): fill a tab.
if [ -z "${ROFI_RETV:-}" ]; then
    pkill -x rofi && exit 0      # SUPER + W a second time: close
    still="$(t "Static")" moving="$(t "Animated")" theme="$(t "Theme")"
    exec rofi -show "$still" -show-icons -theme "$HOME/.config/rofi/wallpaper.rasi" \
        -modes "$still:$SELF static,$moving:$SELF animated,$theme:$SELF theme"
fi

if [ "$ROFI_RETV" = 1 ]; then
    [ -n "${ROFI_INFO:-}" ] || exit 0
    if [ "$1" = theme ]; then
        setsid -f "$HERE/theme.sh" "$ROFI_INFO" >/dev/null 2>&1 </dev/null
    else
        setsid -f "$HERE/wallpaper.sh" set "$ROFI_INFO" >/dev/null 2>&1 </dev/null
    fi
    exit 0
fi

printf '\0no-custom\x1ftrue\n'
case "$1" in
    static)   list_files static   'png|jpe?g|webp|bmp' ;;
    animated) list_files animated 'mp4|webm|mkv|mov|gif' ;;
    theme)    list_themes ;;
esac
