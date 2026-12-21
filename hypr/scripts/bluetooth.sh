#!/usr/bin/env bash
# Bluetooth : bluetooth.sh toggle  allume / éteint (clic droit sur la barre)
if bluetoothctl show | grep -q "Powered: yes"; then
    bluetoothctl power off >/dev/null && notify-send -t 1500 "Bluetooth" "Éteint"
else
    rfkill unblock bluetooth
    bluetoothctl power on >/dev/null && notify-send -t 1500 "Bluetooth" "Allumé"
fi
