#!/usr/bin/env bash
# Jouer à sa Xbox à distance (Greenlight, Flatpak).
# On évite le script de lancement du paquet : ses pilotes graphiques embarqués plantent
# ici, et la vidéo serait alors décodée par le processeur.
exec flatpak run --command=zypak-wrapper.sh io.github.unknownskl.greenlight \
    /app/main/greenlight-desktop --ozone-platform=wayland \
    --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks,AcceleratedVideoDecodeLinuxGL "$@"
