#!/usr/bin/env python3
"""On-screen bubble for the volume, microphone and brightness keys.

Runs for the whole session (started by hyprland.lua) and stays invisible. scripts/osd.sh
changes the value, then writes one line to the pipe $XDG_RUNTIME_DIR/rice-osd:
    volume 45 0        (percentage, muted 0/1)
    mic 0 1
    brightness 60
The bubble shows up at the bottom of the screen, follows the key while it is held,
then fades out. Clicks go through it. Needs python-gobject, gtk3 and gtk-layer-shell.
"""
import os
import stat
import sys
from pathlib import Path

import cairo
import fcntl
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, GLibUnix, Gtk, GtkLayerShell as Layer  # noqa: E402

PIPE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "rice-osd"
COLORS = Path.home() / ".local/state/rice/colors.sh"
FALLBACK = dict(base="1d161b", surface="271d24", overlay="3f2e39", muted="8f7485", text="fbeaf2",
                accent="ffbddb", gold="ffd8a0", love="ffb4ab")
SHOW_MS = 1300                         # how long the bubble stays after the last key press

ICONS = {"volume": ["󰕿", "󰖀", "󰕾"], "mic": ["󰍬"], "brightness": ["󰃞", "󰃟", "󰃠"]}
MUTED = {"volume": "󰝟", "mic": "󰍭"}

CSS = """
* {{ font-family: "JetBrainsMono Nerd Font"; color: #{text}; }}
window {{ background: transparent; }}
.bubble {{ background: alpha(#{base}, 0.94); border: 2px solid #{accent}; border-radius: 22px; padding: 10px 18px; }}
.bubble.muted {{ border-color: #{muted}; }}
.icon {{ font-size: 22px; color: #{accent}; min-width: 30px; }}
.bubble.brightness .icon {{ color: #{gold}; }}
.bubble.muted .icon {{ color: #{muted}; }}
.value {{ font-size: 14px; font-weight: bold; min-width: 44px; }}
progressbar trough {{ min-height: 8px; min-width: 200px; border-radius: 4px; background: #{overlay}; border: none; }}
progressbar progress {{ min-height: 8px; border-radius: 4px; background: #{accent}; border: none; }}
.bubble.brightness progressbar progress {{ background: #{gold}; }}
.bubble.muted progressbar progress {{ background: #{muted}; }}
.bubble.over progressbar progress {{ background: #{love}; }}
"""


def colors():
    c = dict(FALLBACK)
    try:
        c.update(p.split("=", 1) for p in COLORS.read_text().split() if "=" in p)
    except OSError:
        pass
    return c


class Osd:
    def __init__(self):
        w = self.window = Gtk.Window()
        Layer.init_for_window(w)
        Layer.set_namespace(w, "rice-osd")
        Layer.set_layer(w, Layer.Layer.OVERLAY)
        Layer.set_anchor(w, Layer.Edge.BOTTOM, True)
        Layer.set_margin(w, Layer.Edge.BOTTOM, 90)
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.NONE)
        w.set_app_paintable(True)
        visual = w.get_screen().get_rgba_visual()
        if visual:
            w.set_visual(visual)

        self.box = Gtk.Box(spacing=12)
        self.box.get_style_context().add_class("bubble")
        self.icon = Gtk.Label()
        self.icon.get_style_context().add_class("icon")
        self.bar = Gtk.ProgressBar(valign=Gtk.Align.CENTER)
        self.value = Gtk.Label(xalign=1)
        self.value.get_style_context().add_class("value")
        for widget in (self.icon, self.bar, self.value):
            self.box.add(widget)
        w.add(self.box)
        w.connect("realize", self.click_through)
        self.hide_id = 0
        self.css = None
        self.theme = None

    def click_through(self, *_):
        self.window.get_window().input_shape_combine_region(cairo.Region(), 0, 0)   # clicks go through

    def load_theme(self):
        """reads the colors again only when theme.sh changed them"""
        try:
            stamp = COLORS.stat().st_mtime
        except OSError:
            stamp = None
        if stamp == self.theme and self.css:
            return
        self.theme = stamp
        if self.css:
            Gtk.StyleContext.remove_provider_for_screen(Gdk.Screen.get_default(), self.css)
        self.css = Gtk.CssProvider()
        self.css.load_from_data(CSS.format(**colors()).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER)

    def show(self, kind, value, muted=False):
        self.load_theme()
        style = self.box.get_style_context()
        for cls in ("volume", "mic", "brightness", "muted", "over"):
            style.remove_class(cls)
        style.add_class(kind)
        if muted:
            style.add_class("muted")
        icons = ICONS[kind]
        self.icon.set_text(MUTED[kind] if muted else icons[min(len(icons) - 1, value * len(icons) // 101)])
        self.bar.set_fraction(min(value, 100) / 100)
        self.value.set_text(f"{value}%")
        self.window.show_all()
        if self.hide_id:
            GLib.source_remove(self.hide_id)
        self.hide_id = GLib.timeout_add(SHOW_MS, self.hide)

    def hide(self):
        self.hide_id = 0
        self.window.hide()
        return False

    def line(self, text):
        parts = text.split()
        try:
            kind, value = parts[0], int(float(parts[1]))
            muted = len(parts) > 2 and parts[2] == "1"
        except (IndexError, ValueError):
            return
        if kind in ICONS:
            self.show(kind, max(0, value), muted)


def main():
    lock = open(f"{PIPE}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)      # one bubble at a time
    except OSError:
        return
    if PIPE.exists() and not stat.S_ISFIFO(PIPE.stat().st_mode):
        PIPE.unlink()
    if not PIPE.exists():
        os.mkfifo(PIPE, 0o600)
    # opened for reading AND writing: the pipe never "ends" when a writer leaves
    fd = os.open(PIPE, os.O_RDWR | os.O_NONBLOCK)
    osd = Osd()
    buffer = b""

    def readable(*_):
        nonlocal buffer
        try:
            buffer += os.read(fd, 4096)
        except BlockingIOError:
            return True
        *lines, buffer = buffer.split(b"\n")
        if lines:
            osd.line(lines[-1].decode(errors="replace"))     # only the latest one matters
        return True

    GLibUnix.fd_add_full(GLib.PRIORITY_DEFAULT, fd, GLib.IOCondition.IN, readable)
    Gtk.main()


if __name__ == "__main__":
    sys.exit(main())
