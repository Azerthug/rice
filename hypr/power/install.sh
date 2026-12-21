#!/usr/bin/env bash
# Appui long sur le bouton d'alimentation = éteindre. À lancer avec sudo.
#   sudo bash install.sh          teste le bouton, puis installe le service
#   sudo bash install.sh remove   désinstalle
set -euo pipefail

[ "$EUID" -eq 0 ] || { echo "À lancer avec sudo : sudo bash $0"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
BIN=/usr/local/lib/rice/appui-long.py
UNIT=/etc/systemd/system/rice-appui-long.service

if [ "${1:-}" = remove ]; then
    systemctl disable --now rice-appui-long.service || true
    rm -f "$UNIT" "$BIN"
    systemctl daemon-reload
    echo "Désinstallé."
    exit 0
fi

systemctl stop rice-appui-long.service 2>/dev/null || true   # pas d'extinction pendant le test
/usr/bin/python3 -I "$HERE/appui-long.py" --test || { echo "Rien n'a été installé."; exit 1; }

# Copie hors du dossier personnel : un service root ne doit pas lancer un fichier modifiable par tous
install -D -o root -g root -m 755 "$HERE/appui-long.py" "$BIN"
cat > "$UNIT" <<UNITEOF
[Unit]
Description=Appui long sur le bouton d'alimentation = éteindre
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
systemctl is-active --quiet rice-appui-long.service && echo "C'est installé : appui d'une seconde = éteindre."
