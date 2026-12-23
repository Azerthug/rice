#!/usr/bin/env bash
# Play your Xbox remotely (Greenlight, Flatpak).
# Skips the package's launch script: its bundled graphics drivers crash here,
# and the video would then be decoded by the CPU.
exec flatpak run --command=zypak-wrapper.sh io.github.unknownskl.greenlight \
    /app/main/greenlight-desktop --ozone-platform=wayland \
    --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks,AcceleratedVideoDecodeLinuxGL "$@"
