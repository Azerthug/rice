#!/usr/bin/env bash
# Installe le rice Hyprland pour Framework Laptop 12 sous Arch.
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
CFG="$HOME/.config"

PACKAGES=(
    hyprland hyprlock hypridle hyprpaper
    waybar mako fuzzel kitty rofi
    brightnessctl playerctl wl-clipboard cliphist grim slurp wf-recorder
    pipewire wireplumber pavucontrol
    network-manager-applet iio-sensor-proxy power-profiles-daemon
    ttf-jetbrains-mono-nerd jq gcc socat libnotify wayland-protocols
    matugen imagemagick ffmpeg intel-media-driver
    xdg-desktop-portal-hyprland hyprpolkitagent
    squeekboard python-gobject gtk3 gtk-layer-shell
    bluez bluez-utils blueman nautilus
)

echo "→ Installation des paquets (pacman)"
sudo pacman -S --needed "${PACKAGES[@]}"

echo "→ Liens symboliques ~/.config → $SRC"
stamp="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$CFG"
chmod +x "$SRC"/hypr/scripts/*.sh
for d in hypr waybar kitty fuzzel mako rofi; do
    # Déjà relié à ce dossier : rien à faire
    [ "$(readlink -f "$CFG/$d")" = "$SRC/$d" ] && continue
    if [ -e "$CFG/$d" ] || [ -L "$CFG/$d" ]; then
        mv "$CFG/$d" "$CFG/$d.bak-$stamp"
        echo "   sauvegarde : $CFG/$d.bak-$stamp"
    fi
    ln -s "$SRC/$d" "$CFG/$d"
done

# CLAUDE.md global (présent seulement dans le repo privé)
if [ -f "$SRC/claude/CLAUDE.md" ]; then
    mkdir -p "$HOME/.claude"
    [ -e "$HOME/.claude/CLAUDE.md" ] && [ ! -L "$HOME/.claude/CLAUDE.md" ] && mv "$HOME/.claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md.bak-$stamp"
    ln -sfn "$SRC/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
fi

echo "→ Script de bascule de session accessible depuis GNOME aussi"
mkdir -p "$HOME/.local/bin"
ln -sf "$SRC/hypr/scripts/switch-session.sh" "$HOME/.local/bin/switch-session"

echo "→ Fonctions de terminal du rice dans ~/.bashrc"
grep -qs 'kitty/rice.bash' "$HOME/.bashrc" || \
    echo "[ -f \"$SRC/kitty/rice.bash\" ] && . \"$SRC/kitty/rice.bash\"   # fonctions du rice" >> "$HOME/.bashrc"

echo "→ Dossiers des fonds d'écran et thème de départ"
mkdir -p "$HOME/Pictures/Wallpapers/static" "$HOME/Pictures/Wallpapers/animated"
# Applis GTK3 (blueman, pavucontrol…) en sombre, comme le reste
if ! grep -qs prefer-dark "$CFG/gtk-3.0/settings.ini"; then
    mkdir -p "$CFG/gtk-3.0"
    [ -s "$CFG/gtk-3.0/settings.ini" ] || echo "[Settings]" > "$CFG/gtk-3.0/settings.ini"
    sed -i '/^\[Settings\]/a gtk-application-prefer-dark-theme=1' "$CFG/gtk-3.0/settings.ini"
fi

# Les dossiers s'ouvrent dans Fichiers
xdg-mime default org.gnome.Nautilus.desktop inode/directory

# Bluetooth : service au démarrage, icône de blueman masquée (la barre a déjà la sienne)
sudo systemctl enable --now bluetooth
gsettings set org.blueman.general plugin-list "['!StatusNotifierItem']"

[ -f "$HOME/.local/state/rice/theme" ] || "$SRC/hypr/scripts/theme.sh" bubblegum

# Bouton stylet du mode tablette utilisable au doigt
sudo bash "$SRC/hypr/tablet/tactile-install.sh"

mkdir -p "$HOME/Images"
sudo systemctl enable --now power-profiles-daemon.service || true

cat <<'EOF'

Terminé.

À faire à la main :
  • Fonds animés, depuis l'AUR : yay -S mpvpaper
  • Notes au stylet (facultatif) : sudo pacman -S rnote
  • Vue d'ensemble (SUPER deux fois) : bash hypr/expo/build.sh
  • Fonds d'écran : bash hypr/wallpapers/build.sh, hypr/goldfish/build.sh et hypr/skipped/build.sh
  • Appui long sur le bouton d'alimentation = éteindre : sudo bash hypr/power/install.sh
  • Jouer à sa Xbox à distance (facultatif) : bash hypr/xbox/install.sh
  • Partage de fichiers (SUPER + S) : flatpak install flathub org.localsend.localsend_app
  • Raccourci GNOME pour revenir sur Hyprland : Paramètres → Clavier → Raccourcis
    personnalisés, commande : switch-session hyprland
  • Déconnecte-toi puis choisis « Hyprland » dans GDM.
EOF
