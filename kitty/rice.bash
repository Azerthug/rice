# The rice's terminal functions, loaded by ~/.bashrc (see install.sh).

# cmatrix paints its background with the theme's color 0, lighter than kitty's
# background: that drew an opaque rectangle. While cmatrix runs, color 0 takes
# the background color (which kitty leaves transparent), then goes back.
cmatrix() {
    local bg
    bg=$(sed -n 's/^background //p' "$HOME/.local/state/rice/kitty.conf" 2>/dev/null)
    [ -n "$bg" ] && printf '\e]4;0;%s\e\\' "$bg"
    command cmatrix "$@"
    [ -n "$bg" ] && printf '\e]104;0\e\\'
}
