#!/usr/bin/env python3
"""Tablet mode interface: touch bar, gestures from the edges, quick panel.

- swipe from the top: panel (volume, brightness, playback, tools)
- swipe from the bottom: leave fullscreen, otherwise open the apps
- swipe from the left or right: change workspace (handled by Hyprland)

Started and stopped by scripts/tablet.sh. Needs python-gobject, gtk3 and gtk-layer-shell.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell as Layer

import tactile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from i18n import t  # noqa: E402  (on-screen texts, in the rice language)

SCRIPTS = Path.home() / ".config/hypr/scripts"
COLORS = Path.home() / ".local/state/rice/colors.sh"
RUN = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
STYLUS, ROTATE_LOCK = RUN / "rice-stylus", RUN / "rotate.lock"
QUICK = Path.home() / ".config/hypr/quick/quick.py"   # the bar's quick panel (Wi-Fi, Bluetooth…)
EDGE = 12            # thickness of the gesture areas, at the top and bottom
BOTTOM_START = 0.05  # raw swipe: starts in the bottom 5 % of the screen...
SWIPE_UP = 0.08      # ...and goes up by at least 8 % of its height
SWIPE = 45           # distance to travel to trigger a gesture


# ── Commands ─────────────────────────────────────
def run(*cmd):
    subprocess.Popen([str(c) for c in cmd], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def read(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=1).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def script(name, *args):
    run(SCRIPTS / name, *args)


def dispatch(lua):
    run("hyprctl", "dispatch", lua)


def apps():
    script("launcher.sh")          # the same launcher as SUPER + Space, adapted to tablet mode


def leave_fullscreen():
    """leaves fullscreen; returns False if there was none"""
    try:
        full = json.loads(read("hyprctl", "activewindow", "-j") or "{}").get("fullscreen", 0)
    except ValueError:
        full = 0
    if full:
        dispatch('hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" })')
    return bool(full)


def swipe_from_bottom(u0, v0, u1, v1):
    """raw touchscreen swipe (see tactile.py): from the bottom edge upwards, in fullscreen =
    leave fullscreen. Works even when Hyprland doesn't pass the touch on (stylus mode…).
    Outside fullscreen the bottom gesture strip already opens the apps."""
    try:
        screen = next(m for m in json.loads(read("hyprctl", "monitors", "-j")) if m["name"] == "eDP-1")
    except (ValueError, StopIteration):
        return
    (_, y0), (_, y1) = (tactile.rotate(u, v, screen["transform"] % 4) for u, v in ((u0, v0), (u1, v1)))
    if y0 >= 1 - BOTTOM_START and y0 - y1 >= SWIPE_UP:
        GLib.idle_add(lambda: leave_fullscreen() and False)


def toggle_stylus():
    """stylus mode: turns touch off so the palm doesn't get in the way (the stylus still works)"""
    on = not STYLUS.exists()
    STYLUS.touch() if on else STYLUS.unlink()
    run("hyprctl", "eval", f"hl.config({{ input = {{ touchdevice = {{ enabled = {str(not on).lower()} }} }} }})")
    run("notify-send", "-t", "2500", t("Stylus"), (t("Touch off: tap the icon to turn it back on")
        + ("" if tactile.find() else " " + t("(with the stylus)"))) if on else t("Touch back on"))
    return on


NOTES = next((a for a in ("rnote", "xournalpp") if shutil.which(a)), None)


# ── Widgets ──────────────────────────────────────
def button(icon, tip, action, label=None):
    b = Gtk.Button()
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
    image = Gtk.Label(label=icon)
    image.get_style_context().add_class("icon")
    box.add(image)
    if label:
        box.add(Gtk.Label(label=t(label)))
    b.add(box)
    b.icon = image
    b.set_tooltip_text(t(tip))
    b.get_accessible().set_name(t(tip))
    b.connect("clicked", lambda _: action())
    return b


def mark(widget, on):
    ctx = widget.get_style_context()
    ctx.add_class("on") if on else ctx.remove_class("on")


def layer_window(name, layer, *edges, zone=0):
    w = Gtk.Window()
    Layer.init_for_window(w)
    Layer.set_namespace(w, name)
    Layer.set_layer(w, layer)
    for e in edges:
        Layer.set_anchor(w, e, True)
    Layer.set_exclusive_zone(w, zone)
    w.set_app_paintable(True)
    visual = w.get_screen().get_rgba_visual()
    if visual:
        w.set_visual(visual)
    return w


class Edge:
    """invisible strip at the screen edge, which detects a swipe inwards"""

    def __init__(self, edge, action):
        self.sign = 1 if edge == Layer.Edge.TOP else -1
        self.action, self.done = action, False
        w = layer_window("rice-edge", Layer.Layer.OVERLAY, edge, Layer.Edge.LEFT, Layer.Edge.RIGHT, zone=-1)
        w.set_size_request(-1, EDGE)
        area = Gtk.EventBox()
        w.add(area)
        self.drag = Gtk.GestureDrag.new(area)
        self.drag.connect("drag-begin", lambda *_: setattr(self, "done", False))
        self.drag.connect("drag-update", self.update)
        w.show_all()

    def update(self, _gesture, _dx, dy):
        if not self.done and dy * self.sign > SWIPE:
            self.done = True
            self.action()


class Panel:
    """quick panel; tap outside to close it"""

    def __init__(self):
        self.win = layer_window("rice-panel", Layer.Layer.OVERLAY, Layer.Edge.TOP, Layer.Edge.BOTTOM,
                                Layer.Edge.LEFT, Layer.Edge.RIGHT, zone=-1)
        back = Gtk.EventBox()
        back.connect("button-release-event", lambda *_: self.hide())
        card = Gtk.EventBox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=16)
        card.connect("button-release-event", lambda *_: True)      # don't close when the panel itself is touched
        card.get_style_context().add_class("card")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=18)
        box.set_size_request(560, -1)

        self.volume = self.slider(box, "󰕾", "Volume", lambda v: run("wpctl", "set-volume", "-l", "1.0",
                                                                     "@DEFAULT_AUDIO_SINK@", f"{v:.0f}%"), 0)
        # never 0: the screen would go black
        self.light = self.slider(box, "󰃠", t("Brightness"), lambda v: run("brightnessctl", "-c", "backlight", "set", f"{v:.0f}%"), 3)

        self.title = Gtk.Label(ellipsize=3, max_width_chars=48)
        self.title.get_style_context().add_class("subtle")
        box.add(self.title)
        media = Gtk.Box(spacing=10, homogeneous=True)
        media.add(button("󰒮", "Previous", lambda: self.player("previous")))
        self.play = button("󰐊", "Play / pause", lambda: self.player("play-pause"))
        media.add(self.play)
        media.add(button("󰒭", "Next", lambda: self.player("next")))
        self.media = media
        box.add(media)

        grid = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        self.rotation = button("󰑵", "Lock rotation", self.toggle_rotation, "Rotation")
        tools = [
            self.rotation,
            button("󰊓", "Fullscreen", self.then(lambda: dispatch(
                'hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" })')), "Fullscreen"),
            button("󰹑", "Screenshot", self.then(self.capture), "Capture"),
            button("󰤨", "Wi-Fi", self.then(lambda: run(QUICK, "wifi")), "Wi-Fi"),
            button("󰂯", "Bluetooth", self.then(lambda: run(QUICK, "bluetooth")), "Bluetooth"),
            button("󰁹", "Battery", self.then(lambda: run(QUICK, "battery")), "Battery"),
            button("󰂚", "Notifications", self.then(lambda: run(QUICK, "notifications")), "Notifications"),
            button("󰸉", "Wallpapers and themes", self.then(lambda: script("wallpaper-menu.sh")), "Wallpapers"),
            button("󰌾", "Lock", self.then(lambda: script("lock.sh")), "Lock"),
            button("󰌢", "Back to laptop mode", self.then(lambda: script("tablet.sh", "off")), "Laptop mode"),
            button("󰐥", "Power", self.then(lambda: script("powermenu.sh")), "Shut down"),
            button("󰅖", "Close this panel", self.hide, "Close"),
        ]
        for i, b in enumerate(tools):
            grid.attach(b, i % 4, i // 4, 1, 1)
        box.add(grid)

        card.add(box)
        back.add(card)
        self.win.add(back)
        back.show_all()
        self.timer = None

    def slider(self, parent, icon, name, action, low):
        row = Gtk.Box(spacing=14)
        label = Gtk.Label(label=icon)
        label.get_style_context().add_class("icon")
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, 100, 1)
        scale.set_draw_value(False)
        scale.set_hexpand(True)
        scale.get_accessible().set_name(name)
        scale.busy = False
        scale.connect("value-changed", lambda s: None if scale.busy else action(s.get_value()))
        row.add(label)
        row.add(scale)
        parent.add(row)
        return scale

    def set_quietly(self, scale, text):
        """updates the slider without running the command again"""
        try:
            value = float(text)
        except ValueError:
            return
        scale.busy = True
        scale.set_value(value)
        scale.busy = False

    def then(self, action):
        def go():
            self.hide()
            GLib.timeout_add(150, lambda: action() and False)     # let the panel disappear first
        return go

    def capture(self):
        pictures = Path.home() / "Images"
        pictures.mkdir(exist_ok=True)
        run("sh", "-c", 'sleep 0.3; f="$1/capture-$(date +%F-%H%M%S).png"; '
                        'grim "$f" && notify-send -t 2500 "$2" "$f"', "sh", pictures, t("Capture"))

    def toggle_rotation(self):
        on = not ROTATE_LOCK.exists()
        script("rotate-lock.sh")
        mark(self.rotation, on)

    def player(self, cmd):
        run("playerctl", cmd)
        GLib.timeout_add(250, lambda: self.refresh_media() and False)

    def refresh_media(self):
        info = read("playerctl", "metadata", "--format", "{{status}}\t{{title}}").split("\t", 1)
        playing = len(info) == 2
        self.title.set_text(info[1] if playing else t("Nothing playing"))
        self.play.icon.set_text("󰏤" if info[0] == "Playing" else "󰐊")
        self.media.set_sensitive(playing)
        return True

    def show(self):
        volume = read("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@").split()
        if len(volume) > 1:
            self.set_quietly(self.volume, str(float(volume[1]) * 100))
        light = read("brightnessctl", "-c", "backlight", "-m").split(",")
        if len(light) > 3:
            self.set_quietly(self.light, light[3].rstrip("%"))
        mark(self.rotation, ROTATE_LOCK.exists())
        self.refresh_media()
        self.win.show()
        if self.timer is None:
            self.timer = GLib.timeout_add(2000, self.refresh_media)

    def hide(self):
        self.win.hide()
        if self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None

    def toggle(self):
        self.hide() if self.win.get_visible() else self.show()


class Bar:
    """bottom bar, with its reserved space; hidden under fullscreen videos"""

    def __init__(self, panel):
        w = layer_window("rice-tablet-bar", Layer.Layer.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT)
        Layer.auto_exclusive_zone_enable(w)
        row = Gtk.Box(spacing=8, margin=6, margin_bottom=EDGE)
        row.get_style_context().add_class("bar")

        row.pack_start(button("󰀻", "Apps", apps), False, False, 0)
        row.pack_start(button("󰖲", "Windows", lambda: script("windows.sh")), False, False, 0)
        if NOTES:
            row.pack_start(button("󰎞", "Notes", lambda: run(NOTES)), False, False, 0)

        spaces = Gtk.Box()
        spaces.add(button("󰅁", "Previous workspace", lambda: script("ws-grid.sh", "go", "left")))
        self.space = Gtk.Label(width_chars=2)
        spaces.add(self.space)
        spaces.add(button("󰅂", "Next workspace", lambda: script("ws-grid.sh", "go", "right")))
        row.set_center_widget(spaces)

        self.pen = button("󰏪", "Stylus mode (turns touch off)", self.toggle_pen)
        self.finger = None
        for b in (button("󰅖", "Close the window", lambda: dispatch("hl.dsp.window.close()")),
                  button("󰒓", "Quick panel", panel.toggle),
                  button("󰌌", "Keyboard", lambda: script("osk.sh", "toggle")),
                  self.pen):
            row.pack_end(b, False, False, 0)
        w.add(row)
        w.show_all()
        self.win = w
        self.show_pen(STYLUS.exists())
        self.refresh()
        self.listen()

    def toggle_pen(self):
        self.show_pen(toggle_stylus())

    def show_pen(self, on):
        """colors the button; in stylus mode, also watches for finger taps on it"""
        mark(self.pen, on)
        if self.finger:
            self.finger.close()
            self.finger = None
        path = tactile.find() if on else None
        if path:
            try:
                self.finger = tactile.Reader(path, self.finger_tap)
            except OSError:
                pass                 # the stylus is still there

    def finger_tap(self, u, v):
        """finger tap in stylus mode: only counts on the button, if it is visible"""
        try:
            screen = next(m for m in json.loads(read("hyprctl", "monitors", "-j")) if m["name"] == "eDP-1")
            full = json.loads(read("hyprctl", "activewindow", "-j") or "{}").get("fullscreen", 0)
        except (ValueError, StopIteration):
            return
        if full == 2 or screen["transform"] > 3:
            return
        u, v = tactile.rotate(u, v, screen["transform"])
        size = [screen["width"] / screen["scale"], screen["height"] / screen["scale"]]
        if screen["transform"] % 2:
            size.reverse()
        x, y = u * size[0], v * size[1] - (size[1] - self.win.get_allocated_height())   # bar coordinates
        a = self.pen.get_allocation()
        if a.x - 4 <= x <= a.x + a.width + 4 and a.y - 4 <= y <= a.y + a.height + 4:
            GLib.idle_add(self.toggle_pen)

    def refresh(self):
        try:
            self.space.set_text(str(json.loads(read("hyprctl", "activeworkspace", "-j"))["id"]))
        except (ValueError, KeyError):
            pass

    def listen(self):
        """follows the workspace changes reported by Hyprland"""
        path = RUN / "hypr" / os.environ["HYPRLAND_INSTANCE_SIGNATURE"] / ".socket2.sock"
        self.conn = Gio.SocketClient().connect(Gio.UnixSocketAddress.new(str(path)), None)
        self.stream = Gio.DataInputStream.new(self.conn.get_input_stream())
        self.stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self.event)

    def event(self, stream, result):
        line, _ = stream.read_line_finish_utf8(result)
        if line is None:
            Gtk.main_quit()          # Hyprland has stopped
            return
        if line.startswith(("workspacev2>>", "focusedmon>>")):
            self.refresh()
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self.event)


# ── Theme colors ─────────────────────────────────
CSS = """
* {{ font-family: "JetBrainsMono Nerd Font"; font-size: 14px; color: #{text}; }}
window {{ background: transparent; }}
.card {{ background: alpha(#{base}, 0.97); border: 2px solid #{accent}; border-radius: 18px; }}
.icon {{ font-size: 24px; }}
.subtle {{ color: #{subtle}; }}
button {{ background: alpha(#{surface}, 0.95); background-image: none; border: none; box-shadow: none;
          text-shadow: none; border-radius: 14px; min-width: 52px; min-height: 52px; padding: 2px 6px; }}
.card button {{ min-height: 68px; }}
button:active, button.on {{ background: #{accent}; }}
button:active label, button.on label {{ color: #{base}; }}
button:disabled label {{ color: #{muted}; }}
scale {{ min-height: 48px; }}
scale trough {{ min-height: 14px; border-radius: 7px; background: #{overlay}; border: none; }}
scale highlight {{ min-height: 14px; border-radius: 7px; background: #{accent}; border: none; }}
scale slider {{ min-width: 32px; min-height: 32px; margin: -10px; border-radius: 16px; background: #{text};
                background-image: none; border: none; box-shadow: none; }}
"""
FALLBACK = dict(base="1d161b", surface="271d24", overlay="3f2e39", muted="8f7485", subtle="c2a3b5",
                text="fbeaf2", accent="ffbddb")


def load_css(provider):
    colors = dict(FALLBACK)
    try:
        colors.update(pair.split("=", 1) for pair in COLORS.read_text().split() if "=" in pair)
    except OSError:
        pass
    provider.load_from_data(CSS.format(**colors).encode())


def main():
    provider = Gtk.CssProvider()
    load_css(provider)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                             Gtk.STYLE_PROVIDER_PRIORITY_USER)
    monitor = Gio.File.new_for_path(str(COLORS)).monitor_file(Gio.FileMonitorFlags.NONE, None)
    monitor.connect("changed", lambda *a: load_css(provider)
                    if a[3] == Gio.FileMonitorEvent.CHANGES_DONE_HINT else None)

    panel = Panel()
    bar = Bar(panel)
    edges = [Edge(Layer.Edge.TOP, panel.show), Edge(Layer.Edge.BOTTOM, lambda: leave_fullscreen() or apps())]
    # Swipe up from the bottom read straight from the touchscreen: leaves fullscreen for sure
    path = tactile.find()
    try:
        swipes = tactile.Reader(path, lambda *_: None, swipe_from_bottom) if path else None
    except OSError:                  # no access to the touchscreen (tactile-install.sh not run)
        swipes = None
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, Gtk.main_quit)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 10, lambda: panel.toggle() or True)   # SIGUSR1: panel
    Gtk.main()
    del bar, edges, swipes


if __name__ == "__main__":
    main()
