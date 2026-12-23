#!/usr/bin/env python3
"""Type to search: on an empty workspace, typing opens the launcher with what you typed.

Runs for the whole session (started by hyprland.lua). It follows Hyprland's events; while
the active workspace has no window, it keeps an invisible 1-pixel surface that takes the
keyboard. The first letter opens rofi (scripts/launcher.sh) with that letter in the search;
letters typed while rofi starts are not lost (rofi is opened again with all of them).
As soon as a window is there, the surface goes away and the keyboard is untouched.
Shortcuts (SUPER + …) keep working: Hyprland handles them before any surface.
Off in tablet mode. Needs python-gobject, gtk3, gtk-layer-shell and socat.
"""
import fcntl
import json
import os
import subprocess
import time
from pathlib import Path

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, GLibUnix, Gtk, GtkLayerShell as Layer  # noqa: E402

RUN = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
LAUNCHER = Path(__file__).resolve().parents[1] / "scripts/launcher.sh"
EVENTS = ("workspace", "openwindow", "closewindow", "movewindow", "activespecial",
          "focusedmon", "closelayer")       # anything that can change "is this workspace empty?"


def hypr(*args):
    try:
        return json.loads(subprocess.run(["hyprctl", *args, "-j"], capture_output=True,
                                         text=True, timeout=2).stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}


class TypeAhead:
    def __init__(self):
        w = self.window = Gtk.Window()
        Layer.init_for_window(w)
        Layer.set_namespace(w, "rice-typeahead")
        Layer.set_layer(w, Layer.Layer.TOP)
        Layer.set_anchor(w, Layer.Edge.TOP, True)
        Layer.set_anchor(w, Layer.Edge.LEFT, True)
        Layer.set_exclusive_zone(w, -1)
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.EXCLUSIVE)
        w.set_default_size(1, 1)
        w.set_app_paintable(True)
        visual = w.get_screen().get_rgba_visual()
        if visual:
            w.set_visual(visual)
        w.connect("draw", lambda _w, cr: True)                      # draws nothing
        w.connect("realize", lambda *_: w.get_window().input_shape_combine_region(cairo.Region(), 0, 0))
        w.connect("key-press-event", self.key)
        w.connect("focus-out-event", self.focus_lost)
        self.typed = ""            # letters typed since rofi was asked for
        self.sent = ""             # what rofi was opened with
        self.check_id = 0

    # ── is the active workspace empty? ──
    def schedule(self):
        if not self.check_id:
            self.check_id = GLib.timeout_add(60, self.check)

    def check(self):
        self.check_id = 0
        ws = hypr("activeworkspace")
        monitors = hypr("monitors")
        mon = next((m for m in monitors if m.get("focused")), {}) if isinstance(monitors, list) else {}
        special = (mon.get("specialWorkspace") or {}).get("id", 0)
        empty = ws.get("windows", 1) == 0 and not special and not (RUN / "rice-tablet").exists()
        if empty and not self.window.get_visible():
            self.typed = self.sent = ""
            self.window.show_all()
        elif not empty and self.window.get_visible():
            self.window.hide()
        return False

    # ── typing ──
    def key(self, _w, event):
        mods = event.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK |
                              Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.MOD4_MASK)
        text = event.string
        if mods or not text or not text.isprintable() or (text == " " and not self.typed):
            return False
        self.typed += text
        if not self.sent:
            self.open(self.typed)
        return True

    def open(self, text):
        self.sent = text
        subprocess.Popen([str(LAUNCHER), text], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)

    def focus_lost(self, *_):
        """rofi took the keyboard: if more letters came in while it started, reopen it with all of them"""
        if self.sent and self.typed != self.sent:
            subprocess.run(["pkill", "-x", "rofi"])
            time.sleep(0.05)
            self.open(self.typed)           # the new rofi takes the keyboard again: we come back here
        else:
            self.typed = self.sent = ""     # rofi has everything: the next letters start a new search
        return False


def main():
    lock = open(RUN / "rice-typeahead.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)        # one at a time
    except OSError:
        return
    sock = RUN / "hypr" / os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "") / ".socket2.sock"
    events = subprocess.Popen(["socat", "-U", "-", f"UNIX-CONNECT:{sock}"], stdout=subprocess.PIPE,
                              stdin=subprocess.DEVNULL)
    app = TypeAhead()
    fd = events.stdout.fileno()
    os.set_blocking(fd, False)
    buffer = b""

    def readable(*_):
        nonlocal buffer
        try:
            chunk = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if not chunk:                     # Hyprland stopped
            Gtk.main_quit()
            return False
        buffer += chunk
        *lines, buffer = buffer.split(b"\n")
        if any(line.split(b">>")[0].decode(errors="ignore").startswith(EVENTS) for line in lines):
            app.schedule()
        return True

    GLibUnix.fd_add_full(GLib.PRIORITY_DEFAULT, fd, GLib.IOCondition.IN | GLib.IOCondition.HUP, readable)
    app.schedule()
    try:
        Gtk.main()
    finally:
        events.terminate()


if __name__ == "__main__":
    main()
