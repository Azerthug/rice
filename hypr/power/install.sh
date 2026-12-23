#!/usr/bin/env bash
# Long press on the power button = shut down. Run with sudo.
#   sudo bash install.sh          tests the button, then installs the service
#   sudo bash install.sh remove   uninstalls
set -euo pipefail

[ "$EUID" -eq 0 ] || { echo "Run with sudo: sudo bash $0"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
BIN=/usr/local/lib/rice/appui-long.py
UNIT=/etc/systemd/system/rice-appui-long.service

if [ "${1:-}" = remove ]; then
    systemctl disable --now rice-appui-long.service || true
    rm -f "$UNIT" "$BIN"
    systemctl daemon-reload
    echo "Uninstalled."
    exit 0
fi

systemctl stop rice-appui-long.service 2>/dev/null || true   # no shutdown during the test
/usr/bin/python3 -I "$HERE/appui-long.py" --test || { echo "Nothing was installed."; exit 1; }

# Copied out of the home folder: a root service must not run a file anyone can edit
install -D -o root -g root -m 755 "$HERE/appui-long.py" "$BIN"
cat > "$UNIT" <<UNITEOF
[Unit]
Description=Long press on the power button = shut down
ConditionPathExists=/dev/cros_ec

[Service]
ExecStart=$BIN
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNITEOF
systemctl daemon-reload
systemctl enable --now rice-appui-long.service
sleep 1
systemctl is-active --quiet rice-appui-long.service && echo "Installed: a one-second press = shut down."
