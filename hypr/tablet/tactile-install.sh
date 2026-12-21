#!/usr/bin/env bash
# Laisse la session ouverte lire l'écran tactile, pour que le bouton stylet réponde au doigt.
#   sudo bash tactile-install.sh          installe
#   sudo bash tactile-install.sh remove   désinstalle
set -euo pipefail

[ "$EUID" -eq 0 ] || { echo "À lancer avec sudo : sudo bash $0"; exit 1; }
RULE=/etc/udev/rules.d/70-rice-tactile.rules

if [ "${1:-}" = remove ]; then
    rm -f "$RULE"
else
    # Seulement l'écran tactile : ni le clavier, ni la souris
    echo 'SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_TOUCHSCREEN}=="1", TAG+="uaccess"' > "$RULE"
fi
udevadm control --reload
udevadm trigger --action=change --subsystem-match=input --property-match=ID_INPUT_TOUCHSCREEN=1 --settle
echo "C'est fait."
