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

# SSH keys: the passphrase is asked once, then the agent keeps the key unlocked until logout
[ -S "$XDG_RUNTIME_DIR/ssh-agent.socket" ] && export SSH_AUTH_SOCK="$XDG_RUNTIME_DIR/ssh-agent.socket"

# Closed lid: suspend after 10 min on battery, or never (hypr/scripts/lid.sh). lidsleep = toggle
alias lidsleep="$HOME/.config/hypr/scripts/lid.sh safety"

# Rice health check: what should run, runs? ricecheck --fix restarts what is missing (hypr/scripts/doctor.sh)
alias ricecheck="$HOME/.config/hypr/scripts/doctor.sh"
