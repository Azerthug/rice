#!/usr/bin/env bash
# Follows the accelerometer (iio-sensor-proxy) and records the orientation.
# The screen only rotates in tablet mode, and only if rotation isn't locked.

RUN="${XDG_RUNTIME_DIR:-/tmp}"
HERE="$(dirname "$(readlink -f "$0")")"

command -v monitor-sensor >/dev/null || { notify-send "autorotate" "monitor-sensor not found (package iio-sensor-proxy)"; exit 1; }

# If rotation looks reversed on your machine, swap the values 1 and 3 below.
monitor-sensor --accel | while read -r line; do
    case "$line" in
        *orientation*normal*)    n=0 ;;
        *orientation*left-up*)   n=1 ;;
        *orientation*bottom-up*) n=2 ;;
        *orientation*right-up*)  n=3 ;;
        *) continue ;;
    esac
    echo "$n" > "$RUN/rice-orientation"
    "$HERE/tablet.sh" rotate
done
