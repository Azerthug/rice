#!/usr/bin/env python3
"""Capture tool (SUPER + Shift + S): you select an area with the mouse right away.

A discreet panel stuck to the left edge of the screen unfolds when the mouse goes over
it. It lets you change your mind before releasing the selection:
  - Photo / Video: what to do with the chosen area;
  - Area (default), Window (click on a window), Screen (the whole screen, right away).
Photos: copied to the clipboard and saved in ~/Images.
Videos: saved in ~/Videos (needs wf-recorder); the same shortcut stops them.
Escape or right-click cancels. Needs python-gobject, gtk3, gtk-layer-shell, grim and slurp.
"""
import json
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, GLibUnix, Gtk, GtkLayerShell as Layer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from i18n import t  # noqa: E402  (on-screen texts, in the rice language)

HOME = Path.home()
COLORS = HOME / ".local/state/rice/colors.sh"
FALLBACK = dict(base="1d161b", surface="271d24", overlay="3f2e39", subtle="c2a3b5",
                text="fbeaf2", accent="ffbddb")


def theme():
    c = dict(FALLBACK)
    try:
        c.update(p.split("=", 1) for p in COLORS.read_text().split() if "=" in p)
    except OSError:
        pass
    return c


def read(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def notify(*args):
    subprocess.Popen(["notify-send", *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def folder(kind):
    """~/Images for photos (as before), the user's Videos folder for videos"""
    d = HOME / "Images"
    if kind == "VIDEOS":
        found = read("xdg-user-dir", "VIDEOS").strip()
        d = Path(found) if found and Path(found) != HOME else HOME / "Videos"
    d.mkdir(parents=True, exist_ok=True)
    return d


def focused_monitor():
    try:
        return next(m["name"] for m in json.loads(read("hyprctl", "monitors", "-j")) if m["focused"])
    except (ValueError, StopIteration, KeyError):
        return ""


def window_boxes():
    """the visible windows, in slurp's format ("x,y widthxheight")"""
    try:
        shown = {m["activeWorkspace"]["id"] for m in json.loads(read("hyprctl", "monitors", "-j"))}
        return "".join(f'{c["at"][0]},{c["at"][1]} {c["size"][0]}x{c["size"][1]}\n'
                       for c in json.loads(read("hyprctl", "clients", "-j"))
                       if c.get("mapped") and not c.get("hidden") and c["workspace"]["id"] in shown)
    except (ValueError, KeyError):
        return ""


CSS = """
* {{ font-family: "JetBrainsMono Nerd Font"; font-size: 13px; color: #{text}; }}
window {{ background: transparent; }}
.handle {{ background: alpha(#{accent}, 0.35); border-radius: 0 6px 6px 0; min-width: 5px; min-height: 110px; margin-right: 9px; }}
.card {{ background: alpha(#{base}, 0.97); border: 2px solid #{accent}; border-left: none;
         border-radius: 0 16px 16px 0; padding: 10px 8px; }}
.title {{ color: #{accent}; font-weight: bold; margin-bottom: 4px; }}
button {{ background: alpha(#{surface}, 0.95); background-image: none; border: none; box-shadow: none;
          text-shadow: none; border-radius: 12px; padding: 8px 12px; outline: none; }}
button:hover {{ background: #{overlay}; }}
button.on {{ background: alpha(#{accent}, 0.22); }}
button.on label {{ color: #{accent}; }}
button.quit label {{ color: #{subtle}; }}
separator {{ background: #{overlay}; min-height: 1px; margin: 4px 2px; }}
"""


class Capture:
    def __init__(self):
        self.c = theme()
        self.mode = "photo"                     # or "video"
        self.target = "area"                    # or "window"
        self.slurp = None
        self.gen = 0                            # to ignore the end of a slurp we stopped ourselves
        self.window = None
        self.start_slurp()
        # the panel opens just after slurp, so it sits above its dimmed overlay
        GLib.timeout_add(250, self.build_panel)

    # ── Selection ──────────────────────────────
    def start_slurp(self):
        self.stop_slurp()
        self.gen += 1
        gen, c = self.gen, self.c
        cmd = ["slurp", "-d", "-b", f"#{c['base']}88", "-c", f"#{c['accent']}ff", "-s", "#00000000", "-w", "2"]
        boxes = None
        if self.target == "window":
            boxes = window_boxes()
            cmd += ["-r", "-B", f"#{c['accent']}33"]
        self.slurp = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, text=True)
        self.slurp.stdin.write(boxes or "")
        self.slurp.stdin.close()
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, self.slurp.pid, lambda _p, st: self.selected(gen, st))

    def stop_slurp(self):
        if self.slurp and self.slurp.poll() is None:
            self.gen += 1                       # its end no longer counts
            self.slurp.terminate()

    def selected(self, gen, status):
        if gen != self.gen:
            return
        zone = self.slurp.stdout.read().strip() if status == 0 else ""
        if not zone:                            # Escape or right-click: cancel everything
            Gtk.main_quit()
            return
        self.finish(zone)

    # ── Panel ──────────────────────────────────
    def build_panel(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.format(**self.c).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER)
        w = self.window = Gtk.Window()
        Layer.init_for_window(w)
        Layer.set_layer(w, Layer.Layer.OVERLAY)
        Layer.set_anchor(w, Layer.Edge.LEFT, True)
        Layer.set_namespace(w, "rice-capture")
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.NONE)   # the keyboard stays with slurp (Escape)

        events = Gtk.EventBox()
        events.connect("enter-notify-event", lambda *_: self.reveal(True))
        events.connect("leave-notify-event", self.leave)
        events.connect("button-press-event", lambda *_: self.reveal(True))   # with a finger: one tap is enough
        row = Gtk.Box()
        self.revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_RIGHT,
                                     transition_duration=160)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.get_style_context().add_class("card")
        title = Gtk.Label(label=t("Capture"), xalign=0)
        title.get_style_context().add_class("title")
        card.add(title)
        self.buttons = {}
        for key, icon, text in (("photo", "", "Photo"), ("video", "", "Video"), (None, None, None),
                                ("area", "", "Area"), ("window", "", "Window"), ("screen", "", "Screen"),
                                (None, None, None), ("quit", "", "Cancel")):
            if key is None:
                card.add(Gtk.Separator())
                continue
            b = Gtk.Button(label=f"{icon}  {t(text)}")
            b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, k=key: self.choose(k))
            if key == "quit":
                b.get_style_context().add_class("quit")
            self.buttons[key] = b
            card.add(b)
        self.revealer.add(card)
        handle = Gtk.Box()
        handle.get_style_context().add_class("handle")
        handle.set_valign(Gtk.Align.CENTER)
        row.add(self.revealer)
        row.add(handle)
        events.add(row)
        w.add(events)
        self.refresh()
        w.show_all()
        return False

    def reveal(self, on):
        self.revealer.set_reveal_child(on)

    def leave(self, _w, ev):
        if ev.detail != Gdk.NotifyType.INFERIOR:  # really left (not just moved onto a button)
            self.reveal(False)

    def refresh(self):
        for key, b in self.buttons.items():
            ctx = b.get_style_context()
            (ctx.add_class if key in (self.mode, self.target) else ctx.remove_class)("on")

    def choose(self, key):
        if key == "quit":
            self.stop_slurp()
            Gtk.main_quit()
        elif key in ("photo", "video"):
            self.mode = key                     # the current selection goes on
        elif key in ("area", "window"):
            if key != self.target:
                self.target = key
                self.start_slurp()              # restart the selection in the right mode
        elif key == "screen":
            self.stop_slurp()
            self.finish("")
        self.refresh()

    # ── Capture ────────────────────────────────
    def finish(self, zone):
        """area in grim/slurp format; empty = the whole screen"""
        if self.window:
            self.window.destroy()               # the panel must not be in the picture
        GLib.timeout_add(250, lambda: self.shoot(zone) or Gtk.main_quit() or False)

    def shoot(self, zone):
        stamp = time.strftime("%Y-%m-%d-%H%M%S")
        where = ["-g", zone] if zone else ["-o", focused_monitor()]
        if self.mode == "photo":
            f = folder("PICTURES") / f"capture-{stamp}.png"
            if subprocess.run(["grim", *where, str(f)]).returncode != 0:
                notify("-u", "critical", t("Capture"), t("The capture failed"))
                return
            with open(f, "rb") as img:
                subprocess.run(["wl-copy", "--type", "image/png"], stdin=img)
            notify("-i", str(f), "-t", "3000", t("Screenshot copied"), t("Saved in ~/Images"))
            return
        if not shutil.which("wf-recorder"):
            notify("-u", "critical", t("Video"), t("Install wf-recorder first: sudo pacman -S wf-recorder"))
            return
        f = folder("VIDEOS") / f"video-{stamp}.mp4"
        subprocess.Popen(["wf-recorder", *where, "-f", str(f)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        notify("-t", "4000", t("Recording"), t("SUPER + Shift + S to stop"))


def main():
    cap = Capture()
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: Gtk.main_quit() or False)
    try:
        Gtk.main()
    finally:
        cap.stop_slurp()                        # no selection overlay left behind


if __name__ == "__main__":
    main()
