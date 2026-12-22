#!/usr/bin/env python3
"""Outil de capture (SUPER + Maj + S) : on sélectionne tout de suite une zone à la souris.

Un panneau discret, collé au bord gauche de l'écran, se déplie quand on passe la souris
dessus. Il permet de changer d'avis avant de lâcher la sélection :
  - Photo / Vidéo : ce qu'on fera de la zone choisie ;
  - Zone (par défaut), Fenêtre (on clique sur une fenêtre), Écran (tout l'écran, tout de suite).
Photos : copiées dans le presse-papiers et rangées dans ~/Images.
Vidéos : rangées dans ~/Videos (il faut wf-recorder) ; le même raccourci les arrête.
Échap ou clic droit annule. Nécessite python-gobject, gtk3, gtk-layer-shell, grim et slurp.
"""
import json
import signal
import shutil
import subprocess
import time
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, GLibUnix, Gtk, GtkLayerShell as Layer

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
    """~/Images pour les photos (comme avant), le dossier Vidéos de l'utilisateur pour les vidéos"""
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
    """les fenêtres visibles, au format de slurp (« x,y largeurxhauteur »)"""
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
        self.mode = "photo"                     # ou "video"
        self.target = "zone"                    # ou "fenetre"
        self.slurp = None
        self.gen = 0                            # pour ignorer la fin d'un slurp qu'on a arrêté nous-mêmes
        self.window = None
        self.start_slurp()
        # le panneau s'ouvre juste après slurp, pour passer au-dessus de son voile
        GLib.timeout_add(250, self.build_panel)

    # ── Sélection ──────────────────────────────
    def start_slurp(self):
        self.stop_slurp()
        self.gen += 1
        gen, c = self.gen, self.c
        cmd = ["slurp", "-d", "-b", f"#{c['base']}88", "-c", f"#{c['accent']}ff", "-s", "#00000000", "-w", "2"]
        boxes = None
        if self.target == "fenetre":
            boxes = window_boxes()
            cmd += ["-r", "-B", f"#{c['accent']}33"]
        self.slurp = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, text=True)
        self.slurp.stdin.write(boxes or "")
        self.slurp.stdin.close()
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, self.slurp.pid, lambda _p, st: self.selected(gen, st))

    def stop_slurp(self):
        if self.slurp and self.slurp.poll() is None:
            self.gen += 1                       # sa fin ne compte plus
            self.slurp.terminate()

    def selected(self, gen, status):
        if gen != self.gen:
            return
        zone = self.slurp.stdout.read().strip() if status == 0 else ""
        if not zone:                            # Échap ou clic droit : on annule tout
            Gtk.main_quit()
            return
        self.finish(zone)

    # ── Panneau ────────────────────────────────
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
        Layer.set_keyboard_mode(w, Layer.KeyboardMode.NONE)   # le clavier reste à slurp (Échap)

        events = Gtk.EventBox()
        events.connect("enter-notify-event", lambda *_: self.reveal(True))
        events.connect("leave-notify-event", self.leave)
        events.connect("button-press-event", lambda *_: self.reveal(True))   # au doigt : un appui suffit
        row = Gtk.Box()
        self.revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_RIGHT,
                                     transition_duration=160)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.get_style_context().add_class("card")
        title = Gtk.Label(label="Capture", xalign=0)
        title.get_style_context().add_class("title")
        card.add(title)
        self.buttons = {}
        for key, text in (("photo", "  Photo"), ("video", "  Vidéo"), (None, None),
                          ("zone", "  Zone"), ("fenetre", "  Fenêtre"), ("ecran", "  Écran"),
                          (None, None), ("quit", "  Annuler")):
            if key is None:
                card.add(Gtk.Separator())
                continue
            b = Gtk.Button(label=text)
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
        if ev.detail != Gdk.NotifyType.INFERIOR:  # vraiment sorti (pas juste passé sur un bouton)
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
            self.mode = key                     # la sélection en cours continue
        elif key in ("zone", "fenetre"):
            if key != self.target:
                self.target = key
                self.start_slurp()              # on recommence la sélection dans le bon mode
        elif key == "ecran":
            self.stop_slurp()
            self.finish("")
        self.refresh()

    # ── Capture ────────────────────────────────
    def finish(self, zone):
        """zone au format grim/slurp ; vide = l'écran entier"""
        if self.window:
            self.window.destroy()               # le panneau ne doit pas être sur la photo
        GLib.timeout_add(250, lambda: self.shoot(zone) or Gtk.main_quit() or False)

    def shoot(self, zone):
        stamp = time.strftime("%Y-%m-%d-%H%M%S")
        where = ["-g", zone] if zone else ["-o", focused_monitor()]
        if self.mode == "photo":
            f = folder("PICTURES") / f"capture-{stamp}.png"
            if subprocess.run(["grim", *where, str(f)]).returncode != 0:
                notify("-u", "critical", "Capture", "La capture a échoué")
                return
            with open(f, "rb") as img:
                subprocess.run(["wl-copy", "--type", "image/png"], stdin=img)
            notify("-i", str(f), "-t", "3000", "Capture copiée", "Enregistrée dans ~/Images")
            return
        if not shutil.which("wf-recorder"):
            notify("-u", "critical", "Vidéo", "Installe d'abord wf-recorder : sudo pacman -S wf-recorder")
            return
        f = folder("VIDEOS") / f"video-{stamp}.mp4"
        subprocess.Popen(["wf-recorder", *where, "-f", str(f)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        notify("-t", "4000", "Enregistrement en cours", "SUPER + Maj + S pour arrêter")


def main():
    cap = Capture()
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: Gtk.main_quit() or False)
    try:
        Gtk.main()
    finally:
        cap.stop_slurp()                        # pas de voile de sélection oublié derrière nous


if __name__ == "__main__":
    main()
