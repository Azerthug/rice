#!/usr/bin/env bash
# Lets the quick panel limit the battery charge (e.g. to 80 %, to make the battery last longer).
#   sudo bash charge-install.sh          installs
#   sudo bash charge-install.sh remove   uninstalls (the battery charges to 100 % again)
# Linux's charge driver (cros_charge_control) refuses to load on Framework laptops unless
# asked to; then a udev rule lets the logged-in user change the limit.
set -euo pipefail

[ "$EUID" -eq 0 ] || { echo "Run with sudo: sudo bash $0"; exit 1; }
CONF=/etc/modprobe.d/rice-charge-control.conf
RULE=/etc/udev/rules.d/70-rice-charge-limit.rules
BAT="$(ls -d /sys/class/power_supply/BAT* | head -1)"

if [ "${1:-}" = remove ]; then
    [ -w "$BAT/charge_control_end_threshold" ] && echo 100 > "$BAT/charge_control_end_threshold"
    rm -f "$CONF" "$RULE"
    udevadm control --reload
    echo "Uninstalled (fully gone after a restart)."
    exit 0
fi

echo "options cros_charge_control probe_with_fwk_charge_control=1" > "$CONF"
# The wheel group (the admin users) may change the limit, like the panel does.
# Only when the battery appears (ACTION=="add"): the battery reports a "change" every few
# seconds, and running the rule each time would start a shell for nothing.
cat > "$RULE" <<'EOF'
SUBSYSTEM=="power_supply", KERNEL=="BAT*", ACTION=="add", RUN+="/bin/sh -c 'for f in /sys%p/charge_control_start_threshold /sys%p/charge_control_end_threshold; do [ -e $f ] && chgrp wheel $f && chmod g+w $f; done'"
EOF
udevadm control --reload
# Kernel updated since the last boot: its modules are gone until a restart (Arch deletes the
# old ones). The settings above are written; the restart loads the driver with them.
if [ ! -d "/lib/modules/$(uname -r)" ]; then
    echo "Installed. The kernel was updated since the last boot: restart to finish."
    exit 0
fi
modprobe -r cros_charge_control 2>/dev/null || true
modprobe cros_charge_control
udevadm trigger --action=add --subsystem-match=power_supply --settle

if [ -e "$BAT/charge_control_end_threshold" ]; then
    echo "Done: the limit can now be set in the quick panel (Battery tab)."
else
    echo "The driver still doesn't offer a limit on this laptop: nothing else to do. Undo with: sudo bash $0 remove"
    exit 1
fi
