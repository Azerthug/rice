#!/usr/bin/env python3
"""Music panel, under the clock: cover, title, controls, and a visualizer in letters.

    music.py          opens the panel (or closes it if it is already open)

Works with any app that shows what it plays to the system (MPRIS: Deezer, Zen, the
web apps, mpv…). With several, chips at the top switch between them.
The visualizer listens to what the speakers play (parec, only while the panel is
open) and draws its bars with the letters of the song title; a small axolotl surfs
on them. Keys: Space = play/pause, ←/→ = previous/next, Escape = close.
Needs python-gobject, gtk3, gtk-layer-shell, playerctl and libpulse (parec).
"""
import cmath
import hashlib
import math
import os
import signal
import struct
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("Playerctl", "2.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import (Gdk, GdkPixbuf, GLib, GLibUnix, Gtk, GtkLayerShell as Layer,  # noqa: E402
                           Pango, PangoCairo, Playerctl)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from i18n import t  # noqa: E402  (on-screen texts, in the rice language)

RUN = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
STATE = RUN / "rice-music"                 # "pid" of the open panel
COVERS = RUN / "rice-music-covers"         # downloaded covers (cleared at logout)
COLORS = Path.home() / ".local/state/rice/colors.sh"
FALLBACK = dict(base="1d161b", surface="271d24", overlay="3f2e39", muted="8f7485", subtle="c2a3b5",
                text="fbeaf2", accent="ffbddb", accent2="cdb9f5", love="ffb4ab", gold="ffd8a0", cyan="a8dcec")
COVER = 128                                # cover size (pixels)
NAMES = {"deezer": "Deezer", "spotify": "Spotify", "firefox": "Zen", "zen": "Zen", "mpv": "mpv",
         "chromium": "Chromium", "vlc": "VLC"}


def read_colors():
    colors = dict(FALLBACK)
    try:
        colors.update(pair.split("=", 1) for pair in COLORS.read_text().split() if "=" in pair)
    except OSError:
        pass
    return colors


def rgb(hex_color, alpha=1.0):
    return tuple(int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (alpha,)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def clock(us):
    s = max(0, int(us / 1e6))
    return f"{s // 60}:{s % 60:02d}"


# ── Listening: what the speakers play → levels per band ──
class Spectrum:
    """reads the speakers' sound (monitor of the default output) and splits it into bands"""
    RATE, N = 11025, 256                   # 256 samples ≈ 23 ms; bins of 43 Hz up to 5.5 kHz

    def __init__(self, bands):
        self.bands = bands
        self.samples = [0.0] * self.N
        self.levels = [0.0] * bands
        self.bass = 0.0
        self.gain = 1e-3                   # automatic gain: follows the loudest recent level
        self.window = [0.5 - 0.5 * math.cos(2 * math.pi * i / (self.N - 1)) for i in range(self.N)]
        bits = self.N.bit_length() - 1
        self.order = [int(f"{i:0{bits}b}"[::-1], 2) for i in range(self.N)]
        self.twiddle = [cmath.exp(-2j * math.pi * k / self.N) for k in range(self.N // 2)]
        # log-spaced band edges between bin 1 (43 Hz) and bin 116 (5 kHz)
        self.edges = [round(1 * (116 / 1) ** (i / bands)) for i in range(bands + 1)]
        for i in range(1, len(self.edges)):
            self.edges[i] = max(self.edges[i], self.edges[i - 1] + 1)
        self.proc = None
        try:
            self.proc = subprocess.Popen(
                ["parec", "-d", "@DEFAULT_MONITOR@", "--raw", "--format=s16le", f"--rate={self.RATE}",
                 "--channels=1", "--latency-msec=25", "--client-name=rice-music"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            threading.Thread(target=self.listen, daemon=True).start()
        except OSError:
            pass                           # no parec: the visualizer just idles

    def listen(self):
        size = 128 * 2                     # half a window at a time, overlapping
        while self.proc and self.proc.poll() is None:
            data = self.proc.stdout.read(size)
            if not data:
                break
            new = struct.unpack(f"<{len(data) // 2}h", data)
            self.samples = self.samples[len(new):] + [s / 32768 for s in new]

    def stop(self):
        if self.proc:
            self.proc.terminate()

    def fft(self, x):
        a = [complex(x[i]) for i in self.order]
        n, half = len(a), 1
        while half < n:
            step = self.N // (half * 2)
            for start in range(0, n, half * 2):
                for k in range(half):
                    w = self.twiddle[k * step] * a[start + k + half]
                    a[start + k + half] = a[start + k] - w
                    a[start + k] += w
            half *= 2
        return a

    def update(self):
        spec = self.fft([s * w for s, w in zip(self.samples, self.window)])
        mags = [abs(c) for c in spec[:self.N // 2]]
        raw = []
        for i in range(self.bands):
            lo, hi = self.edges[i], self.edges[i + 1]
            raw.append(max(mags[lo:hi]) * (1 + i / self.bands))       # highs are weaker: lift them
        peak = max(raw)
        self.gain = max(peak, self.gain * 0.995, 1e-3)
        for i, v in enumerate(raw):
            v = (v / self.gain) ** 0.7
            # rises fast, falls slowly: easier to follow by eye
            self.levels[i] = v if v > self.levels[i] else self.levels[i] * 0.82
        self.bass = sum(self.levels[:3]) / 3


# ── The visualizer: bars in letters, and an axolotl that surfs on them ──
class Visualizer(Gtk.DrawingArea):
    COLS, ROWS, CW, CH = 30, 6, 13, 15     # columns, rows, cell size (pixels)

    def __init__(self, colors):
        super().__init__()
        self.set_size_request(self.COLS * self.CW, self.ROWS * self.CH + 22)
        self.colors = colors
        self.spectrum = Spectrum(self.COLS)
        self.letters = "♪"
        self.playing = False
        self.start = time.monotonic()
        self.connect("draw", self.draw)
        GLib.timeout_add(33, self.tick)    # ~30 images per second

    def set_title(self, title):
        letters = "".join(c for c in title if not c.isspace())
        self.letters = letters or "♪"

    def tick(self):
        self.spectrum.update()
        self.queue_draw()
        return True

    def heights(self):
        now = time.monotonic() - self.start
        out = []
        for i, v in enumerate(self.spectrum.levels):
            idle = 0.2 + 0.13 * math.sin(now * 1.3 + i * 0.4) + 0.05 * math.sin(now * 2.9 - i * 0.9)   # a calm swell when silent
            out.append(max(v, idle))
        return out

    def draw(self, _w, cr):
        c = self.colors
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription("JetBrainsMono Nerd Font Bold 10"))
        low, high, top = rgb(c["accent"]), rgb(c["love"]), rgb(c["gold"])
        dim = rgb(c["overlay"])
        base_y = 22 + self.ROWS * self.CH
        hs = self.heights()
        for col, h in enumerate(hs):
            filled = h * self.ROWS
            letter = self.letters[col % len(self.letters)]
            for row in range(self.ROWS):
                k = min(1.0, filled - row)
                if k <= 0:
                    break
                color = mix(low, high, row / (self.ROWS - 1))
                if row == int(filled - 1e-6) and self.spectrum.bass > 0.05:
                    color = top                                        # bright crest
                cr.set_source_rgba(*mix(dim, color, max(0.25, k))[:3], 0.35 + 0.65 * k)
                layout.set_text(letter, -1)
                cr.move_to(col * self.CW + 2, base_y - (row + 1) * self.CH)
                PangoCairo.show_layout(cr, layout)
        self.draw_axolotl(cr, layout, hs, base_y)

    def draw_axolotl(self, cr, layout, hs, base_y):
        """an axolotl drifting from side to side, riding the bars, gills flapping on the bass"""
        now = time.monotonic() - self.start
        x = (0.5 + 0.42 * math.sin(now * 0.35)) * (self.COLS - 7)
        col = int(x) + 3
        surface = max(hs[max(0, col - 2):col + 3]) * self.ROWS * self.CH
        y = base_y - surface - self.CH - 4 - 3 * math.sin(now * 2.2)
        beat = self.spectrum.bass > 0.55
        face = "}(^ᴗ^){" if beat else ("}(•ᴗ•){" if int(now * 2) % 2 else "{(•ᴗ•)}")
        layout.set_font_description(Pango.FontDescription("JetBrainsMono Nerd Font Bold 11"))
        layout.set_text(face, -1)
        cr.set_source_rgba(*rgb(self.colors["accent"]))
        cr.move_to(x * self.CW, max(0, y))
        PangoCairo.show_layout(cr, layout)


# ── The panel ──────────────────────────────────
class Music:
    def __init__(self):
        self.colors = read_colors()
        self.manager = Playerctl.PlayerManager()
        self.manager.connect("name-appeared", lambda _m, name: self.add_player(name))
        self.manager.connect("player-vanished", lambda *_: GLib.idle_add(self.refresh))
        for name in self.manager.props.player_names:
            self.add_player(name, refresh=False)
        self.player = self.pick()
        self.cover_url = None
        self.seeking = False

        w = self.window = Gtk.Window()
        Layer.init_for_window(w)
        Layer.set_namespace(w, "rice-music")
        Layer.set_layer(w, Layer.Layer.OVERLAY)
        for e in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
            Layer.set_anchor(w, e, True)
        Layer.set_exclusive_zone(w, -1)
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.ON_DEMAND)
        w.set_app_paintable(True)
        visual = w.get_screen().get_rgba_visual()
        if visual:
            w.set_visual(visual)
        w.connect("key-press-event", self.key)

        back = Gtk.EventBox()                  # clicking outside the card closes the panel
        back.connect("button-release-event", lambda *_: Gtk.main_quit())
        card = Gtk.EventBox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=44)
        card.connect("button-release-event", lambda *_: True)
        card.get_style_context().add_class("card")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)

        self.chips = Gtk.Box(spacing=6)
        box.add(self.chips)

        top = Gtk.Box(spacing=14)
        self.cover = Gtk.DrawingArea()
        self.cover.set_size_request(COVER, COVER)
        self.cover.connect("draw", self.draw_cover)
        self.pixbuf = None
        top.add(self.cover)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
        self.title = self.label("title", lines=2)
        self.artist = self.label("artist")
        self.album = self.label("subtle")
        for lab in (self.title, self.artist, self.album):
            info.add(lab)
        top.pack_start(info, True, True, 0)
        box.add(top)

        self.visualizer = Visualizer(self.colors)
        box.add(self.visualizer)

        self.progress = Gtk.Box(spacing=8)
        self.pos = self.label("time")
        self.length = self.label("time")
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.001)
        self.scale.set_draw_value(False)
        self.scale.connect("button-press-event", lambda *_: setattr(self, "seeking", True))
        self.scale.connect("button-release-event", self.seek)
        self.progress.add(self.pos)
        self.progress.pack_start(self.scale, True, True, 0)
        self.progress.add(self.length)
        box.add(self.progress)

        controls = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER)
        self.prev = self.button("󰒮", t("Previous"), lambda: self.player and self.player.previous())
        self.play = self.button("󰐊", t("Play / pause"), lambda: self.player and self.player.play_pause(), "big")
        self.next = self.button("󰒭", t("Next"), lambda: self.player and self.player.next())
        for b in (self.prev, self.play, self.next):
            controls.add(b)
        box.add(controls)

        card.add(box)
        back.add(card)
        w.add(back)
        w.show_all()
        self.refresh()
        GLib.timeout_add(500, self.tick)

    # ── players ──
    def add_player(self, name, refresh=True):
        player = Playerctl.Player.new_from_name(name)
        self.manager.manage_player(player)
        for sig in ("playback-status", "metadata"):
            player.connect(sig, lambda *_: GLib.idle_add(self.refresh))
        if refresh:
            GLib.idle_add(self.refresh)

    def pick(self):
        players = self.manager.props.players
        for p in players:
            if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING:
                return p
        return players[0] if players else None

    def alive(self, p):
        return p is not None and p in self.manager.props.players

    def choose(self, p):
        self.player = p
        self.refresh()

    # ── widgets ──
    def label(self, cls, lines=1):
        lab = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=26)
        if lines > 1:
            lab.set_line_wrap(True)
            lab.set_lines(lines)
        lab.get_style_context().add_class(cls)
        return lab

    def button(self, icon, tip, action, cls="round"):
        b = Gtk.Button(label=icon)
        b.set_tooltip_text(tip)
        b.get_style_context().add_class(cls)
        b.connect("clicked", lambda _: action())
        return b

    # ── updates ──
    def refresh(self):
        if not self.alive(self.player):
            self.player = self.pick()
        for child in self.chips.get_children():
            self.chips.remove(child)
        players = self.manager.props.players
        self.chips.set_visible(len(players) > 1)
        for p in players:
            name = p.props.player_name
            chip = Gtk.Button(label=NAMES.get(name.split(".")[0], name.split(".")[0].capitalize()))
            chip.get_style_context().add_class("chip")
            if p == self.player:
                chip.get_style_context().add_class("on")
            chip.connect("clicked", lambda _, p=p: self.choose(p))
            self.chips.add(chip)
        self.chips.show_all()

        p = self.player
        try:
            title = p.get_title() if p else ""
            artist = p.get_artist() if p else ""
            album = p.get_album() if p else ""
            art = p.print_metadata_prop("mpris:artUrl") if p else None
            playing = p.props.playback_status == Playerctl.PlaybackStatus.PLAYING if p else False
        except GLib.Error:
            title = artist = album = art = None
            playing = False
        self.title.set_text(title or t("Nothing playing"))
        self.artist.set_text(artist or "")
        self.album.set_text(album or "")
        self.album.set_visible(bool(album))
        self.visualizer.set_title(title or "")
        self.play.set_label("󰏤" if playing else "󰐊")
        for b in (self.prev, self.play, self.next):
            b.set_sensitive(p is not None)
        self.set_cover(art)
        self.tick()
        return False

    def tick(self):
        """position in the song (every half second)"""
        p, length = self.player, 0
        try:
            if p:
                length = int(p.print_metadata_prop("mpris:length") or 0)
        except (GLib.Error, ValueError):
            length = 0
        self.progress.set_visible(length > 0)     # some apps (Deezer) don't give it
        if length > 0 and not self.seeking:
            try:
                pos = p.get_position()
            except GLib.Error:
                pos = 0
            self.scale.set_value(min(1, pos / length))
            self.pos.set_text(clock(pos))
            self.length.set_text(clock(length))
        return True

    def seek(self, *_):
        self.seeking = False
        try:
            length = int(self.player.print_metadata_prop("mpris:length") or 0)
            if length:
                self.player.set_position(int(self.scale.get_value() * length))
        except (GLib.Error, ValueError, AttributeError):
            pass
        return False

    # ── cover ──
    def set_cover(self, url):
        if url == self.cover_url:
            return
        self.cover_url = url
        self.pixbuf = None
        self.cover.queue_draw()
        if url:
            threading.Thread(target=self.fetch_cover, args=(url,), daemon=True).start()

    def fetch_cover(self, url):
        try:
            if url.startswith("file://"):
                path = Path(urllib.request.url2pathname(url[7:]))
            else:
                COVERS.mkdir(exist_ok=True)
                path = COVERS / hashlib.sha1(url.encode()).hexdigest()
                if not path.exists():
                    with urllib.request.urlopen(url, timeout=8) as r:
                        path.write_bytes(r.read(5_000_000))
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), COVER, COVER, False)
        except Exception:                          # no cover: the placeholder stays
            return
        GLib.idle_add(self.show_cover, url, pix)

    def show_cover(self, url, pix):
        if url == self.cover_url:
            self.pixbuf = pix
            self.cover.queue_draw()
        return False

    def draw_cover(self, _w, cr):
        r = 14
        cr.new_sub_path()
        for cx, cy, a in ((COVER - r, r, -90), (COVER - r, COVER - r, 0), (r, COVER - r, 90), (r, r, 180)):
            cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
        cr.close_path()
        cr.save()
        cr.clip_preserve()
        if self.pixbuf:
            Gdk.cairo_set_source_pixbuf(cr, self.pixbuf, 0, 0)
            cr.paint()
        else:
            cr.set_source_rgba(*rgb(self.colors["surface"]))
            cr.paint()
            layout = PangoCairo.create_layout(cr)
            layout.set_font_description(Pango.FontDescription("JetBrainsMono Nerd Font 44"))
            layout.set_text("󰝚", -1)
            w, h = layout.get_pixel_size()
            cr.set_source_rgba(*rgb(self.colors["muted"]))
            cr.move_to((COVER - w) / 2, (COVER - h) / 2)
            PangoCairo.show_layout(cr, layout)
        cr.restore()
        cr.set_source_rgba(*rgb(self.colors["accent"], 0.6))
        cr.set_line_width(2)
        cr.stroke()

    def key(self, _w, e):
        k = e.keyval
        if k == Gdk.KEY_Escape:
            Gtk.main_quit()
        elif self.player and k == Gdk.KEY_space:
            self.player.play_pause()
        elif self.player and k == Gdk.KEY_Left:
            self.player.previous()
        elif self.player and k == Gdk.KEY_Right:
            self.player.next()
        return True


CSS = """
* {{ font-family: "JetBrainsMono Nerd Font"; font-size: 13px; color: #{text}; }}
window {{ background: transparent; }}
.card {{ background: alpha(#{base}, 0.99); border: 2px solid #{accent}; border-radius: 18px; }}
.title {{ font-weight: bold; font-size: 15px; }}
.artist {{ color: #{accent}; }}
.subtle {{ color: #{subtle}; font-size: 12px; }}
.time {{ color: #{subtle}; font-size: 11px; }}
button {{ background: alpha(#{surface}, 0.95); background-image: none; border: none; box-shadow: none;
          text-shadow: none; outline: none; }}
button:hover {{ background: #{overlay}; }}
button:disabled label {{ color: #{muted}; }}
button.round {{ min-width: 40px; min-height: 40px; padding: 0; border-radius: 20px; }}
button.round label {{ font-size: 18px; }}
button.big {{ min-width: 54px; min-height: 54px; padding: 0; border-radius: 27px; background: #{accent}; }}
button.big:hover {{ background: #{gold}; }}
button.big label {{ font-size: 24px; color: #{base}; }}
button.chip {{ border-radius: 12px; padding: 2px 12px; min-height: 0; }}
button.chip label {{ font-size: 11px; color: #{subtle}; }}
button.chip.on {{ background: alpha(#{accent}, 0.22); }}
button.chip.on label {{ color: #{accent}; }}
scale {{ min-height: 20px; padding: 0; }}
scale trough {{ min-height: 6px; border-radius: 3px; background: #{overlay}; border: none; }}
scale highlight {{ min-height: 6px; border-radius: 3px; background: #{accent}; border: none; }}
scale slider {{ min-width: 14px; min-height: 14px; margin: -5px; border-radius: 7px; background: #{text};
                background-image: none; border: none; box-shadow: none; }}
tooltip {{ background: #{base}; border: 1px solid #{overlay}; border-radius: 8px; }}
"""


def take_over():
    """closes the panel if it is open; returns False if it was (the click just closes it)"""
    try:
        pid = int(STATE.read_text())
        if b"music.py" in Path(f"/proc/{pid}/cmdline").read_bytes():
            os.kill(pid, signal.SIGTERM)
            return False
    except (OSError, ValueError):
        pass
    return True


def main():
    if not take_over():
        return
    STATE.write_text(str(os.getpid()))
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS.format(**read_colors()).encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                             Gtk.STYLE_PROVIDER_PRIORITY_USER)
    panel = Music()
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: Gtk.main_quit() or False)
    try:
        Gtk.main()
    finally:
        panel.visualizer.spectrum.stop()
        try:
            if STATE.read_text() == str(os.getpid()):
                STATE.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    main()
