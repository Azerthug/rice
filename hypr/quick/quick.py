#!/usr/bin/env python3
"""Quick panel for the bar: sound, brightness and night light, Wi-Fi, Bluetooth, battery
and notifications, in the theme colors.

    quick.py sound | brightness | wifi | bluetooth | battery | notifications

Opened by clicking the matching Waybar icon. Clicking the same icon again, pressing
Escape or clicking outside closes it. The full apps (pavucontrol,
nm-connection-editor, blueman) stay on right-click on the icon.
Needs python-gobject, gtk3 and gtk-layer-shell.
"""
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, GLibUnix, Gtk, GtkLayerShell as Layer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from i18n import t  # noqa: E402  (on-screen texts, in the rice language)

COLORS = Path.home() / ".local/state/rice/colors.sh"
STATE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "rice-quick"
PAGES = ["sound", "brightness", "wifi", "bluetooth", "battery", "notifications"]
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
TABLET = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "rice-tablet"     # exists in tablet mode
BATTERY = next(Path("/sys/class/power_supply").glob("BAT*"), None)
OLD_NAMES = {"son": "sound", "lumiere": "brightness"}     # names used before the switch to English


# ── One window at a time ─────────────────────────
def take_over(page):
    """closes the panel already open; returns False if it was the same page (just closing)"""
    try:
        pid, old = STATE.read_text().split()
        # make sure it really is the panel (and not another program that reused its number)
        if b"quick.py" not in Path(f"/proc/{int(pid)}/cmdline").read_bytes():
            return True
        os.kill(int(pid), signal.SIGTERM)
        return old != page
    except (OSError, ValueError):
        return True


# ── Commands ─────────────────────────────────────
def read(*cmd, timeout=2):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def run(*cmd):
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def run_then(cmd, done):
    """runs a command without blocking, then calls done(succeeded, output)"""
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
    except OSError:
        done(False, "")
        return

    def finished(_pid, status):
        done(status == 0, p.stdout.read() if p.stdout else "")
    GLib.child_watch_add(GLib.PRIORITY_DEFAULT, p.pid, finished)


def nm_fields(line):
    """splits a "nmcli -t" line (the ":" inside names are escaped)"""
    return [f.replace("\\:", ":").replace("\\\\", "\\") for f in re.split(r"(?<!\\):", line)]


# ── Widgets ──────────────────────────────────────
def label(text, *classes, **kw):
    w = Gtk.Label(label=text, **{"xalign": 0, **kw})
    for c in classes:
        w.get_style_context().add_class(c)
    return w


def mark(widget, on, name="on"):
    ctx = widget.get_style_context()
    ctx.add_class(name) if on else ctx.remove_class(name)


def icon_button(icon, tip, action):
    b = Gtk.Button(label=icon)
    b.get_style_context().add_class("round")
    b.set_tooltip_text(tip)
    b.get_accessible().set_name(tip)
    b.connect("clicked", lambda _: action())
    return b


def row_button(icon, title, detail, action, active=False):
    """clickable row of a list (device, network…)"""
    b = Gtk.Button()
    b.get_style_context().add_class("row")
    mark(b, active)
    box = Gtk.Box(spacing=12)
    box.add(label(icon, "icon"))
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    text.add(label(title, ellipsize=3, max_width_chars=28))
    if detail:
        text.add(label(detail, "subtle", "small"))
    box.pack_start(text, True, True, 0)
    b.add(box)
    b.connect("clicked", lambda _: action())
    return b


def switch_row(title, active, action):
    box = Gtk.Box(spacing=12)
    box.pack_start(label(title, "title"), True, True, 0)
    sw = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
    sw.busy = False                  # True during an update coming from the system
    sw.connect("notify::active", lambda s, _: action(s.get_active()))
    box.pack_end(sw, False, False, 0)
    return box, sw


class Slider(Gtk.Box):
    """icon (click: mute) + slider + percentage"""

    def __init__(self, icon, name, low, high, action, on_icon=None):
        super().__init__(spacing=12)
        self.action, self.busy = action, False
        self.icon = Gtk.Button(label=icon)
        self.icon.get_style_context().add_class("round")
        self.icon.set_tooltip_text(name)
        if on_icon:
            self.icon.connect("clicked", lambda _: on_icon())
        self.add(self.icon)
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, 1)
        self.scale.set_draw_value(False)
        self.scale.set_hexpand(True)
        self.scale.get_accessible().set_name(name)
        self.scale.connect("value-changed", self.changed)
        self.add(self.scale)
        self.value = label("", "subtle", width_chars=4, xalign=1)
        self.add(self.value)

    def changed(self, s):
        self.value.set_text(f"{s.get_value():.0f}%")
        if not self.busy:
            self.action(s.get_value())

    def set_quietly(self, v):
        self.busy = True
        self.scale.set_value(v)
        self.value.set_text(f"{v:.0f}%")
        self.busy = False


def set_switch(sw, on):
    """moves a switch without running its action"""
    sw.busy = True
    sw.set_active(on)
    sw.busy = False


def clear(box):
    for child in box.get_children():
        box.remove(child)


def section(text):
    return label(text, "section")


# ── Pages ────────────────────────────────────────
class Brightness(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(section(t("Brightness")))
        # never below 3 %: the screen would go black
        self.slider = Slider("󰃠", t("Brightness"), 3, 100,
                             lambda v: run("brightnessctl", "-q", "-c", "backlight", "set", f"{v:.0f}%"))
        self.add(self.slider)

        # night light (scripts/nightlight.sh, with hyprsunset)
        self.add(section(t("Night light")))
        row, self.night = switch_row(t("Warmer colors"), False, self.set_night)
        self.add(row)
        row, self.auto = switch_row(t("Automatic in the evening"), False, self.set_auto)
        self.add(row)
        self.hint = label("", "subtle", "small", wrap=True, max_width_chars=40)
        self.add(self.hint)

    def set_night(self, on):
        if not self.night.busy:
            run(SCRIPTS / "nightlight.sh", "on" if on else "off")

    def set_auto(self, on):
        if not self.auto.busy:
            run(SCRIPTS / "nightlight.sh", "auto", "on" if on else "off")
            GLib.timeout_add(800, lambda: self.refresh() and False)

    def refresh(self):
        parts = read("brightnessctl", "-c", "backlight", "-m").split(",")
        if len(parts) > 3:
            self.slider.set_quietly(float(parts[3].rstrip("%")))
        state = read(str(SCRIPTS / "nightlight.sh"), "status").split()
        ok = len(state) == 2
        for sw in (self.night, self.auto):
            sw.set_sensitive(ok)
        if ok:
            set_switch(self.night, state[0] == "on")
            set_switch(self.auto, state[1] == "auto")
        conf = {}
        try:
            conf = dict(line.split("=", 1) for line in (Path.home() / ".config/rice/nightlight")
                        .read_text().split() if "=" in line)
        except OSError:
            pass
        self.hint.set_text(t("From {evening}:00 to {morning}:00", evening=conf.get("EVENING", "21"),
                             morning=conf.get("MORNING", "7")) if ok
                           else t("Install hyprsunset first: sudo pacman -S hyprsunset"))


class Sound(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(section(t("Output")))
        self.out = Slider("󰕾", t("Volume"), 0, 100, lambda v: self.set_volume("@DEFAULT_AUDIO_SINK@", v),
                          on_icon=lambda: self.mute("@DEFAULT_AUDIO_SINK@"))
        self.add(self.out)
        self.sinks = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(self.sinks)
        self.add(section(t("Microphone")))
        self.mic = Slider("󰍬", t("Microphone"), 0, 100, lambda v: self.set_volume("@DEFAULT_AUDIO_SOURCE@", v),
                          on_icon=lambda: self.mute("@DEFAULT_AUDIO_SOURCE@"))
        self.add(self.mic)
        self.sources = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(self.sources)
        self.add(label(t("Per-app volume is in the full settings."), "subtle", "small",
                       wrap=True))

    def set_volume(self, target, v):
        run("wpctl", "set-volume", target, f"{v:.0f}%")

    def mute(self, target):
        subprocess.run(["wpctl", "set-mute", target, "toggle"], timeout=2)
        self.refresh()

    def level(self, target, slider, icons):
        parts = read("wpctl", "get-volume", target).split()
        if len(parts) > 1:
            muted = "[MUTED]" in parts
            slider.set_quietly(min(float(parts[1]) * 100, 100))
            slider.icon.set_label(icons[muted])
            mark(slider, muted, "muted")

    # readable names for a device's sockets
    PORTS = {"speaker": ("󰓃", "Laptop speakers"), "headphones": ("󰋋", "Headphones (jack)"),
             "hdmi": ("󰡁", "Display (HDMI / USB-C)"), "internal-mic": ("󰍬", "Laptop microphone"),
             "headset-mic": ("󰋎", "Headset microphone (jack)"), "mic": ("󰍬", "Microphone")}

    def port_name(self, port, fallback):
        for key, (icon, text) in self.PORTS.items():
            if key in port["name"]:
                return icon, t(text)
        return "󰓃", port.get("description") or fallback

    def devices(self, kind, box):
        """one row per device, and per socket when it has several (speakers, headphones…)"""
        try:
            items = json.loads(read("pactl", "-f", "json", "list", kind) or "[]")
        except ValueError:
            items = []
        out = kind == "sinks"
        default = read("pactl", "get-default-sink" if out else "get-default-source")
        clear(box)
        for d in items:
            name = d["name"]
            if ".monitor" in name:
                continue
            desc = d.get("description", name)
            if "bluez" in name:              # Bluetooth headphones or speaker
                box.add(row_button("󰂰" if out else "󰋎", desc, "Bluetooth",
                                   lambda n=name: self.choose(out, n), active=name == default))
                continue
            ports = [pt for pt in d.get("ports", []) if pt.get("availability") != "not available"]
            if not ports:
                box.add(row_button("󰓃" if out else "󰍬", desc, None,
                                   lambda n=name: self.choose(out, n), active=name == default))
            for pt in ports:
                icon, text = self.port_name(pt, desc)
                box.add(row_button(icon, text, None, lambda n=name, q=pt["name"]: self.choose(out, n, q),
                                   active=name == default and pt["name"] == d.get("active_port")))
        if out:                              # paired headphones that aren't connected: one click connects them
            for dev in Bluetooth.devices(None):
                if dev["paired"] and not dev["connected"] and dev["icon"].startswith("audio"):
                    box.add(row_button("󰂲", dev["name"], t("Bluetooth · click to connect"),
                                       lambda m=dev["mac"]: self.connect_bt(m)))
        box.show_all()

    def choose(self, out, name, port=None):
        what = "sink" if out else "source"
        subprocess.run(["pactl", f"set-default-{what}", name], timeout=2)
        if port:
            subprocess.run(["pactl", f"set-{what}-port", name, port], timeout=2)
        self.refresh()

    def connect_bt(self, mac):
        # sound moves to the headphones by itself once they connect (WirePlumber)
        run_then(["bluetoothctl", "connect", mac], lambda *_: GLib.timeout_add(1500, lambda: self.refresh() or False))

    def refresh(self):
        self.level("@DEFAULT_AUDIO_SINK@", self.out, ("󰕾", "󰖁"))
        self.level("@DEFAULT_AUDIO_SOURCE@", self.mic, ("󰍬", "󰍭"))
        self.devices("sinks", self.sinks)
        self.devices("sources", self.sources)


class Wifi(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        head, self.switch = switch_row("Wi-Fi", False, self.power)
        head.pack_end(icon_button("󰑐", t("Search for networks"), self.rescan), False, False, 0)
        self.add(head)
        self.status = label("", "subtle", "small")
        self.add(self.status)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.set_min_content_height(120)
        scroll.set_max_content_height(330)
        scroll.set_propagate_natural_height(True)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroll.add(self.list)
        self.add(scroll)
        self.asking = None           # network whose password we are asking for
        self.scanned = False

    def power(self, on):
        if not self.switch.busy:
            subprocess.run(["nmcli", "radio", "wifi", "on" if on else "off"], timeout=3)
            GLib.timeout_add(1500, lambda: self.refresh() and False)

    def rescan(self):
        self.status.set_text(t("Searching for networks…"))

        def done(*_):
            def later():
                self.status.set_text("")
                self.refresh()
            GLib.timeout_add(3000, lambda: later() and False)
        run_then(["nmcli", "dev", "wifi", "rescan"], done)

    def connect_to(self, net, password=None):
        self.status.set_text(t("Connecting to {name}…", name=net['ssid']))
        known = net["ssid"] in self.known
        if known and not password:
            cmd = ["nmcli", "connection", "up", "id", net["ssid"]]
        else:
            cmd = ["nmcli", "dev", "wifi", "connect", net["ssid"]]
            if password:
                cmd += ["password", password]

        def done(ok, out):
            if ok:
                self.asking = None
                self.status.set_text(t("Connected to {name}", name=net['ssid']))
            elif net["secure"] and not password:
                self.asking = net["ssid"]               # unknown or rejected key: ask for it
                self.status.set_text(t("Password needed"))
            else:
                self.status.set_text(t("Connection failed: wrong password?") if password else t("Connection failed"))
            self.refresh()
        run_then(cmd, done)

    def disconnect(self, net):
        run_then(["nmcli", "connection", "down", "id", net["ssid"]], lambda *_: self.refresh())

    def password_row(self, net):
        box = Gtk.Box(spacing=8)
        entry = Gtk.Entry(visibility=False, placeholder_text=t("Password for {name}", name=net['ssid']), hexpand=True)
        entry.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        go = lambda *_: entry.get_text() and self.connect_to(net, entry.get_text())
        entry.connect("activate", go)
        box.add(entry)
        box.add(icon_button("󰁔", t("Connect"), go))
        GLib.idle_add(entry.grab_focus)
        if TABLET.exists():                  # no keyboard in tablet mode: bring up the on-screen one
            run(SCRIPTS / "osk.sh", "show")
        return box

    def refresh(self):
        if not self.scanned:             # first opening: look for networks around
            self.scanned = True
            self.rescan()
        on = read("nmcli", "radio", "wifi") == "enabled"
        self.switch.busy = True
        self.switch.set_active(on)
        self.switch.busy = False
        self.known = {nm_fields(l)[0] for l in read("nmcli", "-t", "-f", "NAME,TYPE", "connection", "show").splitlines()
                      if l.endswith(":802-11-wireless")}
        nets = {}
        for line in read("nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY,FREQ", "dev", "wifi", "list",
                         "--rescan", "no").splitlines():
            f = nm_fields(line)
            if len(f) < 5 or not f[1]:
                continue
            net = dict(used=f[0] == "*", ssid=f[1], signal=int(f[2] or 0), secure=bool(f[3]),
                       band="5 GHz" if f[4].startswith("5") else t("2.4 GHz"))
            old = nets.get(net["ssid"])
            if not old or net["used"] or (not old["used"] and net["signal"] > old["signal"]):
                nets[net["ssid"]] = net
        order = sorted(nets.values(), key=lambda n: (not n["used"], n["ssid"] not in self.known, -n["signal"]))
        clear(self.list)
        if not on:
            self.list.add(label(t("Wi-Fi is off"), "subtle"))
        for net in order[:15]:
            bars = "󰤨󰤥󰤢󰤟"[min(3, (100 - net["signal"]) // 25)]
            detail = (t("Connected") + " · " if net["used"] else t("Saved") + " · " if net["ssid"] in self.known else "") \
                + net["band"] + (" · 󰌾" if net["secure"] else "")
            action = (lambda n=net: self.disconnect(n)) if net["used"] else (lambda n=net: self.connect_to(n))
            self.list.add(row_button(bars, net["ssid"], detail, action, active=net["used"]))
            if self.asking == net["ssid"]:
                self.list.add(self.password_row(net))
        self.list.show_all()


class Bluetooth(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        head, self.switch = switch_row("Bluetooth", False, self.power)
        self.scan_button = icon_button("󰑐", t("Search for devices"), self.scan)
        head.pack_end(self.scan_button, False, False, 0)
        self.add(head)
        self.status = label("", "subtle", "small")
        self.add(self.status)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(self.list)
        self.scanner = None

    def power(self, on):
        if not self.switch.busy:
            # blocked radio (airplane mode, sometimes after sleep): unblock it first, or "power on" fails
            cmd = "rfkill unblock bluetooth; bluetoothctl power on" if on else "bluetoothctl power off"
            run_then(["sh", "-c", cmd], lambda *_: self.refresh())

    def scan(self):
        if self.scanner:
            return
        self.status.set_text(t("Searching for 20 s: put the device in pairing mode"))
        self.scanner = subprocess.Popen(["bluetoothctl", "--timeout", "20", "scan", "on"],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        mark(self.scan_button, True)

        def tick():
            self.refresh()
            if self.scanner.poll() is None:
                return True
            self.scanner = None
            mark(self.scan_button, False)
            self.status.set_text("")
            return False
        GLib.timeout_add(2000, tick)

    def act(self, dev):
        mac, name = dev["mac"], dev["name"]
        if dev["connected"]:
            self.status.set_text(t("Disconnecting {name}…", name=name))
            cmd = ["bluetoothctl", "disconnect", mac]
        elif dev["paired"]:
            self.status.set_text(t("Connecting to {name}…", name=name))
            cmd = ["bluetoothctl", "--timeout", "15", "connect", mac]
        else:
            self.status.set_text(t("Pairing {name}…", name=name))
            cmd = ["sh", "-c", 'bluetoothctl --timeout 20 pair "$1" && bluetoothctl trust "$1" '
                               '&& bluetoothctl --timeout 15 connect "$1"', "sh", mac]

        def done(ok, _out):
            self.status.set_text("" if ok else t("Failed with {name}: is it on and in range?", name=name))
            self.refresh()
        run_then(cmd, done)

    def devices(self):
        devs = []
        for line in read("bluetoothctl", "devices").splitlines():
            parts = line.split(" ", 2)
            if len(parts) < 3 or parts[0] != "Device":
                continue
            info = read("bluetoothctl", "info", parts[1])
            get = lambda key: (re.search(rf"^\s*{key}: (.*)$", info, re.M) or [None, ""])[1]
            battery = re.search(r"Battery Percentage: 0x[0-9a-f]+ \((\d+)\)", info)
            dev = dict(mac=parts[1], name=get("Alias") or parts[2], icon=get("Icon"),
                       paired=get("Paired") == "yes", connected=get("Connected") == "yes",
                       battery=battery.group(1) if battery else None)
            # unknown devices without a real name (just an address): hidden
            if dev["paired"] or not re.fullmatch(r"[0-9A-F-]{17}", dev["name"]):
                devs.append(dev)
        return sorted(devs, key=lambda d: (not d["connected"], not d["paired"], d["name"].lower()))

    def refresh(self):
        on = "Powered: yes" in read("bluetoothctl", "show")
        self.switch.busy = True
        self.switch.set_active(on)
        self.switch.busy = False
        self.scan_button.set_sensitive(on)
        clear(self.list)
        if not on:
            self.list.add(label(t("Bluetooth is off"), "subtle"))
        else:
            icons = {"audio-headset": "󰋋", "audio-headphones": "󰋋", "audio-card": "󰓃", "input-gaming": "󰊴",
                     "input-mouse": "󰍽", "input-keyboard": "󰌌", "phone": "󰏲", "computer": "󰟀"}
            devs = self.devices()
            if not devs:
                self.list.add(label(t("No devices: start a search"), "subtle"))
            for d in devs[:12]:
                detail = (t("Connected") if d["connected"] else t("Paired") if d["paired"] else t("New: click to pair")) \
                    + (f" · 󰥉 {d['battery']} %" if d["battery"] else "")
                self.list.add(row_button(icons.get(d["icon"], "󰂯"), d["name"], detail,
                                         lambda d=d: self.act(d), active=d["connected"]))
        self.list.show_all()


class Battery(Gtk.Box):
    PROFILES = [("power-saver", "󰌪", "Power saver"), ("balanced", "󰗑", "Balanced"),
                ("performance", "󱐋", "Performance")]

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        head = Gtk.Box(spacing=12)
        self.icon = label("󰁹", "big-icon")
        head.add(self.icon)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        self.pct = label("", "big")
        self.state = label("", "subtle", "small")
        text.add(self.pct)
        text.add(self.state)
        head.add(text)
        self.add(head)

        self.add(section(t("Power mode")))
        modes = Gtk.Box(spacing=6, homogeneous=True)
        self.modes = {}
        for name, icon, text in self.PROFILES:
            b = Gtk.Button()
            b.get_style_context().add_class("mode")
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            inner.add(label(icon, "icon", xalign=0.5))
            inner.add(label(t(text), "small", xalign=0.5))
            b.add(inner)
            b.connect("clicked", lambda _, n=name: self.set_profile(n))
            modes.add(b)
            self.modes[name] = b
        self.add(modes)

        self.add(section(t("Battery care")))
        row, self.limit = switch_row(t("Stop charging at 80 %"), False, self.set_limit)
        self.add(row)
        self.limit_hint = label("", "subtle", "small", wrap=True, max_width_chars=40)
        self.add(self.limit_hint)
        self.health = label("", "subtle", "small")
        self.add(self.health)

    def set_profile(self, name):
        run("powerprofilesctl", "set", name)
        GLib.timeout_add(400, lambda: self.refresh() and False)

    def threshold(self):
        return BATTERY / "charge_control_end_threshold" if BATTERY else None

    def set_limit(self, on):
        if self.limit.busy:
            return
        value = "80" if on else "100"
        try:
            self.threshold().write_text(value)
            conf = Path.home() / ".config/rice"
            conf.mkdir(parents=True, exist_ok=True)
            (conf / "charge-limit").write_text(value + "\n")     # applied again at each login
        except (OSError, AttributeError):
            set_switch(self.limit, not on)

    def refresh(self):
        def get(name, default=""):
            try:
                return (BATTERY / name).read_text().strip()
            except (OSError, TypeError):
                return default
        pct = int(get("capacity", "0") or 0)
        status = get("status")
        icons = ["󰁺", "󰁼", "󰁾", "󰂀", "󰁹"]
        self.icon.set_text("󰂄" if status == "Charging" else icons[min(4, pct // 21)])
        self.pct.set_text(f"{pct} %")
        device = next((d for d in read("upower", "-e").split() if BATTERY and d.endswith("battery_" + BATTERY.name)), "")
        info = {}
        for line in read("upower", "-i", device).splitlines() if device else []:
            if ":" in line:
                key, value = line.split(":", 1)
                info[key.strip()] = value.strip()
        when = info.get("time to full") if status == "Charging" else info.get("time to empty")
        words = {"Charging": t("Charging"), "Discharging": t("On battery"), "Full": t("Full"),
                 "Not charging": t("Plugged in, not charging")}
        text = words.get(status, status)
        if when:
            text += " · " + (t("full in {time}", time=when) if status == "Charging" else t("{time} left", time=when))
        self.state.set_text(text)

        current = read("powerprofilesctl", "get")
        available = read("powerprofilesctl", "list")
        for name, b in self.modes.items():
            mark(b, name == current)
            b.set_sensitive(name in available)

        full, design = get("charge_full") or get("energy_full"), get("charge_full_design") or get("energy_full_design")
        health = f"{100 * int(full) / int(design):.0f} %" if full and design and int(design) else "?"
        self.health.set_text(t("Battery health: {health} · {cycles} charge cycles", health=health,
                               cycles=get("cycle_count", "?")))

        path = self.threshold()
        can = bool(path and path.exists() and os.access(path, os.W_OK))
        self.limit.set_sensitive(can)
        if can:
            try:
                set_switch(self.limit, int(path.read_text()) < 100)
            except (OSError, ValueError):
                pass
            self.limit_hint.set_text(t("Keeping the battery below 80 % makes it last years longer, "
                                       "if the laptop is often plugged in."))
        else:
            self.limit_hint.set_text(t("To use it, run once in a terminal: "
                                       "sudo bash ~/dotfiles/hypr/power/charge-install.sh"))


class Notifications(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        row, self.dnd = switch_row(t("Do not disturb"), False, self.set_dnd)
        self.add(row)
        self.add(label(t("Urgent warnings (battery…) still show up."), "subtle", "small"))
        self.add(section(t("Recent")))
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.set_min_content_height(80)
        scroll.set_max_content_height(360)
        scroll.set_propagate_natural_height(True)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroll.add(self.list)
        self.add(scroll)
        self.shown = None

    def set_dnd(self, on):
        if not self.dnd.busy:
            run(SCRIPTS / "notifications.sh", "dnd")

    def refresh(self):
        set_switch(self.dnd, "do-not-disturb" in read("makoctl", "mode").split())
        try:
            items = json.loads(read("makoctl", "history", "-j") or "[]")
        except ValueError:
            items = []
        key = [n.get("id") for n in items]
        if key == self.shown:                 # nothing new: the list doesn't jump
            return
        self.shown = key
        clear(self.list)
        if not items:
            self.list.add(label(t("No notifications"), "subtle"))
        for n in items[:30]:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            card.get_style_context().add_class("note")
            card.add(label(n.get("app_name") or "", "subtle", "small", ellipsize=3, max_width_chars=40))
            card.add(label(n.get("summary") or "", "title", ellipsize=3, max_width_chars=36))
            body = re.sub(r"<[^>]+>", "", n.get("body") or "").strip()
            if body:
                card.add(label(body, "small", wrap=True, max_width_chars=40, lines=3, ellipsize=3))
            self.list.add(card)
        self.list.show_all()


# ── Window ───────────────────────────────────────
class Quick:
    def __init__(self, page):
        w = Gtk.Window()
        Layer.init_for_window(w)
        Layer.set_namespace(w, "rice-quick")
        Layer.set_layer(w, Layer.Layer.OVERLAY)
        # Laptop: the whole screen is covered by an invisible area, a click outside closes the panel.
        # Tablet: only the card, so the on-screen keyboard (below this layer) can be tapped; ✕ closes it.
        tablet = TABLET.exists()
        edges = (Layer.Edge.TOP, Layer.Edge.RIGHT) if tablet else \
            (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT)
        for e in edges:
            Layer.set_anchor(w, e, True)
        Layer.set_exclusive_zone(w, -1)
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.ON_DEMAND)    # Escape, and the Wi-Fi password
        w.set_app_paintable(True)
        visual = w.get_screen().get_rgba_visual()
        if visual:
            w.set_visual(visual)
        w.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())

        # the whole screen is an invisible area: clicking outside the panel closes it
        back = Gtk.EventBox()
        back.connect("button-release-event", lambda *_: Gtk.main_quit())
        card = Gtk.EventBox(halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=44,
                            margin_end=10, margin_bottom=10 if tablet else 0, margin_start=10 if tablet else 0)
        card.connect("button-release-event", lambda *_: True)
        card.get_style_context().add_class("card")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=16)
        box.set_size_request(380, -1)

        self.pages = {"sound": Sound(), "brightness": Brightness(), "wifi": Wifi(), "bluetooth": Bluetooth(),
                      "battery": Battery(), "notifications": Notifications()}
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120,
                               vhomogeneous=False, hhomogeneous=True, interpolate_size=True)
        tabs = Gtk.Box(spacing=6, homogeneous=True)
        self.tabs = {}
        for name, icon, tip in (("sound", "󰕾", t("Sound")), ("brightness", "󰃠", t("Brightness")),
                                ("wifi", "󰤨", "Wi-Fi"), ("bluetooth", "󰂯", "Bluetooth"),
                                ("battery", "󰁹", t("Battery")), ("notifications", "󰂚", t("Notifications"))):
            self.stack.add_named(self.pages[name], name)
            tab = Gtk.Button(label=icon)
            tab.get_style_context().add_class("tab")
            tab.set_tooltip_text(tip)
            tab.connect("clicked", lambda _, n=name: self.show(n))
            tabs.add(tab)
            self.tabs[name] = tab
        if tablet:
            close = Gtk.Button(label="󰅖")
            close.get_style_context().add_class("tab")
            close.set_tooltip_text(t("Close"))
            close.connect("clicked", lambda _: Gtk.main_quit())
            tabs.add(close)
        box.add(tabs)
        box.add(self.stack)

        more = self.more = Gtk.Button(label=t("Full settings"))
        more.get_style_context().add_class("link")
        more.connect("clicked", lambda _: self.full())
        box.add(more)

        card.add(box)
        back.add(card)
        w.add(back)
        w.show_all()
        self.show(page)
        GLib.timeout_add(3000, self.tick)

    def show(self, name):
        self.page = name
        STATE.write_text(f"{os.getpid()} {name}")
        for n, tab in self.tabs.items():
            mark(tab, n == name)
        self.stack.set_visible_child_name(name)
        self.more.set_visible(name in ("sound", "wifi", "bluetooth"))
        self.pages[name].refresh()

    def tick(self):
        if self.page in ("sound", "bluetooth", "battery", "notifications"):   # the Wi-Fi list doesn't move under the mouse
            page = self.pages[self.page]
            if not getattr(page, "scanner", None):
                page.refresh()
        return True

    def full(self):
        apps = {"sound": ["pavucontrol"], "brightness": None, "battery": None, "notifications": None,
                "wifi": ["nm-connection-editor"],
                "bluetooth": ["blueman-manager"]}
        cmd = apps[self.page]
        if cmd:
            run(*cmd)
            Gtk.main_quit()


# ── Theme colors ─────────────────────────────────
CSS = """
* {{ font-family: "JetBrainsMono Nerd Font"; font-size: 13px; color: #{text}; }}
window {{ background: transparent; }}
.card {{ background: alpha(#{base}, 0.99); border: 2px solid #{accent}; border-radius: 16px; }}
.icon {{ font-size: 18px; }}
.subtle {{ color: #{subtle}; }}
.small {{ font-size: 11px; }}
.section {{ color: #{accent}; font-weight: bold; margin-top: 4px; }}
.title {{ font-weight: bold; font-size: 14px; }}
button {{ background: alpha(#{surface}, 0.95); background-image: none; border: none; box-shadow: none;
          text-shadow: none; border-radius: 12px; padding: 6px 10px; outline: none; }}
button:hover {{ background: #{overlay}; }}
button.tab {{ min-height: 38px; padding: 6px 4px; }}
button.tab label {{ font-size: 19px; }}
button.tab.on, button.row.on {{ background: alpha(#{accent}, 0.22); }}
button.tab.on label {{ color: #{accent}; }}
button.row {{ padding: 8px 12px; }}
button.round label {{ font-size: 17px; }}
button.round {{ min-width: 36px; min-height: 36px; padding: 0; border-radius: 18px; }}
button.round.on {{ background: #{accent}; }}
button.round.on label {{ color: #{base}; }}
.muted button.round label {{ color: #{love}; }}
.muted scale highlight {{ background: #{muted}; }}
button.mode {{ padding: 8px 4px; }}
button.mode.on {{ background: alpha(#{accent}, 0.22); }}
button.mode.on label {{ color: #{accent}; }}
.big {{ font-size: 22px; font-weight: bold; }}
.big-icon {{ font-size: 34px; color: #{accent}; }}
.note {{ background: alpha(#{surface}, 0.95); border-radius: 12px; padding: 8px 12px; }}
button.link {{ background: transparent; }}
button.link label {{ color: #{subtle}; font-size: 12px; }}
button.link:hover label {{ color: #{accent}; }}
scale {{ min-height: 30px; padding: 0; }}
scale trough {{ min-height: 8px; border-radius: 4px; background: #{overlay}; border: none; }}
scale highlight {{ min-height: 8px; border-radius: 4px; background: #{accent}; border: none; }}
scale slider {{ min-width: 18px; min-height: 18px; margin: -6px; border-radius: 9px; background: #{text};
                background-image: none; border: none; box-shadow: none; }}
switch {{ background: #{overlay}; border: none; border-radius: 14px; }}
switch:checked {{ background: #{accent}; }}
switch slider {{ background: #{text}; background-image: none; border: none; box-shadow: none; border-radius: 12px; }}
entry {{ background: #{surface}; border: 1px solid #{overlay}; border-radius: 10px; padding: 6px 10px;
         box-shadow: none; caret-color: #{accent}; }}
entry:focus {{ border-color: #{accent}; }}
scrollbar {{ background: transparent; border: none; }}
scrollbar slider {{ background: #{overlay}; border-radius: 4px; min-width: 4px; }}
tooltip {{ background: #{base}; border: 1px solid #{overlay}; border-radius: 8px; }}
"""
FALLBACK = dict(base="1d161b", surface="271d24", overlay="3f2e39", muted="8f7485", subtle="c2a3b5",
                text="fbeaf2", accent="ffbddb", love="ffb4ab")


def load_css():
    colors = dict(FALLBACK)
    try:
        colors.update(pair.split("=", 1) for pair in COLORS.read_text().split() if "=" in pair)
    except OSError:
        pass
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS.format(**colors).encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                             Gtk.STYLE_PROVIDER_PRIORITY_USER)


def main():
    page = OLD_NAMES.get(sys.argv[1], sys.argv[1]) if len(sys.argv) > 1 else "sound"
    page = page if page in PAGES else "sound"
    if not take_over(page):
        return                       # same icon clicked again: just close
    load_css()
    Quick(page)
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: Gtk.main_quit() or False)
    try:
        Gtk.main()
    finally:
        try:
            if STATE.read_text().split()[0] == str(os.getpid()):
                STATE.unlink()
        except (OSError, IndexError):
            pass


if __name__ == "__main__":
    main()
