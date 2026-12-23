#!/usr/bin/env bash
# Opens LocalSend (file sharing with nearby devices).
# If it is already open, brings its window to the current workspace.

addr="$(hyprctl clients -j | jq -r '[.[] | select(.class | test("localsend"; "i"))][0].address // empty')"
if [ -n "$addr" ]; then
    ws="$(hyprctl activeworkspace -j | jq -r .id)"
    hyprctl dispatch "hl.dsp.window.move({ workspace = $ws, window = 'address:$addr' })" >/dev/null
    hyprctl dispatch "hl.dsp.focus({ window = 'address:$addr' })" >/dev/null
else
    exec flatpak run org.localsend.localsend_app
fi
