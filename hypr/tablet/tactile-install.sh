#!/usr/bin/env bash
# Lets the logged-in session read the touchscreen, so the stylus button answers to a finger.
#   sudo bash tactile-install.sh          installs
#   sudo bash tactile-install.sh remove   uninstalls
set -euo pipefail

[ "$EUID" -eq 0 ] || { echo "Run with sudo: sudo bash $0"; exit 1; }
RULE=/etc/udev/rules.d/70-rice-tactile.rules

if [ "${1:-}" = remove ]; then
    rm -f "$RULE"
else
    # Only the touchscreen: neither the keyboard nor the mouse
    echo 'SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_TOUCHSCREEN}=="1", TAG+="uaccess"' > "$RULE"
fi
udevadm control --reload
udevadm trigger --action=change --subsystem-match=input --property-match=ID_INPUT_TOUCHSCREEN=1 --settle
echo "Done."
