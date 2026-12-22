# Fonctions de terminal du rice, chargées par ~/.bashrc (voir install.sh).

# cmatrix peint son fond avec la couleur n°0 du thème, plus claire que le fond
# de kitty : ça dessinait un rectangle opaque. Le temps de cmatrix, la couleur
# n°0 prend la couleur du fond (que kitty laisse transparente), puis revient.
cmatrix() {
    local bg
    bg=$(sed -n 's/^background //p' "$HOME/.local/state/rice/kitty.conf" 2>/dev/null)
    [ -n "$bg" ] && printf '\e]4;0;%s\e\\' "$bg"
    command cmatrix "$@"
    [ -n "$bg" ] && printf '\e]104;0\e\\'
}
