#!/usr/bin/env bash
# SUPER + Shift + S: select an area right away, with a discreet panel on the left edge of the screen
# (it unfolds on hover) to choose photo or video, area, window or the whole screen.
# Everything is in hypr/capture/capture.py; this script only handles the "already running" cases.
. "$HOME/.config/hypr/lib/i18n.sh"

# A video is being recorded: the shortcut stops it (wf-recorder finishes the file cleanly on SIGINT)
if pid="$(pgrep -x wf-recorder)"; then
    kill -INT $pid
    notify-send -t 4000 "$(t "Video saved")" "$(t "In") $(xdg-user-dir VIDEOS 2>/dev/null | sed "s|^$HOME|~|")"
    exit 0
fi
# The tool is already open: don't open a second one
pgrep -f "capture/capture.py" >/dev/null && exit 0
exec python3 "$HOME/.config/hypr/capture/capture.py"
