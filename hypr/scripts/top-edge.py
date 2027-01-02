#!/usr/bin/env python3
"""Top edge sensor for the bar's auto-hide (started by waybar-autohide.sh).

An invisible strip, EDGE pixels high, along the top of the screen. When the mouse touches it,
prints "edge>>enter" on its output: the bar script reads it like a Hyprland event. That way
nothing has to ask "where is the cursor?" over and over while the bar is hidden.
In tablet mode the strip is gone (the tablet's own swipe-down area is there).
"""
import os
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, Gtk, GtkLayerShell as Layer  # noqa: E402

EDGE = 1                                         # pixels
TABLET = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "rice-tablet"


def say(text):
    try:
        print(text, flush=True)
    except BrokenPipeError:                      # the bar script stopped: stop too
        Gtk.main_quit()


def main():
    w = Gtk.Window()
    Layer.init_for_window(w)
    Layer.set_namespace(w, "rice-top-edge")
    Layer.set_layer(w, Layer.Layer.OVERLAY)
    for edge in (Layer.Edge.TOP, Layer.Edge.LEFT, Layer.Edge.RIGHT):
        Layer.set_anchor(w, edge, True)
    Layer.set_exclusive_zone(w, -1)
    Layer.set_keyboard_mode(w, Layer.KeyboardMode.NONE)
    w.set_size_request(-1, EDGE)
    w.set_app_paintable(True)
    visual = w.get_screen().get_rgba_visual()
    if visual:
        w.set_visual(visual)
    w.connect("draw", lambda _w, cr: True)                       # draws nothing
    w.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK)
    w.connect("enter-notify-event", lambda *_: say("edge>>enter") or False)

    def follow_tablet(*_):
        """tablet mode: no strip at all (touches go to the tablet's swipe area); back to laptop
        mode: shown again. Hiding the whole window is sturdier than emptying its input region,
        which could stay empty after leaving tablet mode."""
        if TABLET.exists():
            w.hide()
        elif not w.get_visible():
            w.show_all()

    monitor = Gio.File.new_for_path(str(TABLET)).monitor_file(Gio.FileMonitorFlags.NONE, None)
    monitor.connect("changed", follow_tablet)                    # notified, not checked in a loop
    follow_tablet()
    Gtk.main()


if __name__ == "__main__":
    sys.exit(main())
