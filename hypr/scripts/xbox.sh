#!/usr/bin/env bash
# Play your Xbox remotely (Greenlight, Flatpak).
# Skips the package's launch script: its bundled graphics drivers crash here,
# and the video would then be decoded by the CPU.

# Copy patched for keyboard and mouse (speed, top bar); the original app if the patch fails
patch="$(dirname "$(readlink -f "$0")")/../xbox/patch.py"
copy="$(python3 "$patch")" || copy=""

exec flatpak run ${copy:+--app-path="$copy"} --command=zypak-wrapper.sh io.github.unknownskl.greenlight \
    /app/main/greenlight-desktop --ozone-platform=wayland \
    --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks,AcceleratedVideoDecodeLinuxGL "$@"
