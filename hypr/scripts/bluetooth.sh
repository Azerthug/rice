#!/usr/bin/env bash
# Bluetooth: bluetooth.sh toggle  turns it on / off (right-click on the bar)
. "$(dirname "$(readlink -f "$0")")/../lib/i18n.sh"
if bluetoothctl show | grep -q "Powered: yes"; then
    bluetoothctl power off >/dev/null && notify-send -t 1500 "Bluetooth" "$(t "Off")"
else
    rfkill unblock bluetooth
    bluetoothctl power on >/dev/null && notify-send -t 1500 "Bluetooth" "$(t "On")"
fi
