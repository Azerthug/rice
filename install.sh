#!/usr/bin/env bash
# Installs the Hyprland rice for the Framework Laptop 12 on Arch.
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
CFG="$HOME/.config"

PACKAGES=(
    hyprland hyprlock hypridle hyprpaper
    waybar mako fuzzel kitty rofi
    brightnessctl playerctl libpulse wl-clipboard cliphist grim slurp wf-recorder
    pipewire wireplumber pavucontrol
    network-manager-applet iio-sensor-proxy power-profiles-daemon
    ttf-jetbrains-mono-nerd jq gcc pkgconf gtk3 socat libnotify wayland-protocols
    matugen imagemagick ffmpeg intel-media-driver hyprsunset hyprpicker
    xdg-desktop-portal-hyprland hyprpolkitagent
    squeekboard python-gobject gtk3 gtk-layer-shell
    bluez bluez-utils blueman nautilus
)

echo "→ Installing packages (pacman)"
sudo pacman -S --needed "${PACKAGES[@]}"

echo "→ Symlinks ~/.config → $SRC"
stamp="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$CFG"
chmod +x "$SRC"/hypr/scripts/*.sh
for d in hypr waybar kitty fuzzel mako rofi; do
    # Already linked to this folder: nothing to do
    [ "$(readlink -f "$CFG/$d")" = "$SRC/$d" ] && continue
    if [ -e "$CFG/$d" ] || [ -L "$CFG/$d" ]; then
        mv "$CFG/$d" "$CFG/$d.bak-$stamp"
        echo "   backup: $CFG/$d.bak-$stamp"
    fi
    ln -s "$SRC/$d" "$CFG/$d"
done

# Global CLAUDE.md (only in the private repo)
if [ -f "$SRC/claude/CLAUDE.md" ]; then
    mkdir -p "$HOME/.claude"
    [ -e "$HOME/.claude/CLAUDE.md" ] && [ ! -L "$HOME/.claude/CLAUDE.md" ] && mv "$HOME/.claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md.bak-$stamp"
    ln -sfn "$SRC/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
fi

echo "→ Session switch script, reachable from GNOME too"
mkdir -p "$HOME/.local/bin"
ln -sf "$SRC/hypr/scripts/switch-session.sh" "$HOME/.local/bin/switch-session"

echo "→ The rice's terminal functions in ~/.bashrc"
grep -qs 'kitty/rice.bash' "$HOME/.bashrc" || \
    echo "[ -f \"$SRC/kitty/rice.bash\" ] && . \"$SRC/kitty/rice.bash\"   # rice functions" >> "$HOME/.bashrc"

echo "→ Wallpaper folders, starting theme and language"
# A wallpapers/ folder in the repo (kept privately) becomes ~/Pictures/Wallpapers, through a link
if [ -d "$SRC/wallpapers" ] && [ ! -e "$HOME/Pictures/Wallpapers" ]; then
    mkdir -p "$HOME/Pictures" && ln -s "$SRC/wallpapers" "$HOME/Pictures/Wallpapers"
fi
mkdir -p "$HOME/Pictures/Wallpapers/static" "$HOME/Pictures/Wallpapers/animated"
# GTK3 apps (blueman, pavucontrol…) in dark mode, like the rest
if ! grep -qs prefer-dark "$CFG/gtk-3.0/settings.ini"; then
    mkdir -p "$CFG/gtk-3.0"
    [ -s "$CFG/gtk-3.0/settings.ini" ] || echo "[Settings]" > "$CFG/gtk-3.0/settings.ini"
    sed -i '/^\[Settings\]/a gtk-application-prefer-dark-theme=1' "$CFG/gtk-3.0/settings.ini"
fi

# Folders open in Files
xdg-mime default org.gnome.Nautilus.desktop inode/directory

# Bluetooth: service at startup, blueman's icon hidden (the bar already has one)
sudo systemctl enable --now bluetooth
gsettings set org.blueman.general plugin-list "['!StatusNotifierItem']"

[ -f "$HOME/.local/state/rice/theme" ] || "$SRC/hypr/scripts/theme.sh" bubblegum
[ -f "$CFG/rice/lang" ] || { mkdir -p "$CFG/rice"; echo en > "$CFG/rice/lang"; }
"$SRC/hypr/scripts/language.sh" apply

# "Language" entry in the launcher, to switch between English and French
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/rice-language.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Language
Comment=Rice language: English or French
Exec=$SRC/hypr/scripts/language.sh
Icon=preferences-desktop-locale
Categories=Settings;
Keywords=langue;language;english;français;french;
DESKTOP

# SSH agent: a key's passphrase is typed once per session (see kitty/rice.bash)
systemctl --user enable --now ssh-agent.socket

# Tablet mode stylus button usable with a finger
sudo bash "$SRC/hypr/tablet/tactile-install.sh"

mkdir -p "$HOME/Images"
sudo systemctl enable --now power-profiles-daemon.service || true

cat <<'EOF'

Done.

To do by hand:
  • Animated wallpapers, from the AUR: yay -S mpvpaper
  • Stylus notes (optional): sudo pacman -S rnote
  • Workspace overview (SUPER twice): bash hypr/expo/build.sh
  • Wallpapers: bash hypr/wallpapers/build.sh, hypr/axolotl/build.sh, hypr/goldfish/build.sh
    and hypr/skipped/build.sh
  • Long press on the power button = shut down: sudo bash hypr/power/install.sh
  • 80 % charge limit (Battery tab of the quick panel): sudo bash hypr/power/charge-install.sh
  • Play your Xbox remotely (optional): bash hypr/xbox/install.sh
  • File sharing (SUPER + S): flatpak install flathub org.localsend.localsend_app
  • GNOME shortcut to go back to Hyprland: Settings → Keyboard → Custom
    shortcuts, command: switch-session hyprland
  • Log out, then pick "Hyprland" in GDM.
  • French instead of English: "Language" in the launcher (SUPER + Space).
EOF
