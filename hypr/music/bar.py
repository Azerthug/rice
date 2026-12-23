#!/usr/bin/env python3
"""Music pill for Waybar (module custom/music): what is playing, in one line.

Follows every MPRIS player (Deezer, Zen, the web apps, mpv…) and prints one JSON line
per change. Nothing playing: empty text, so Waybar hides the pill.
Clicks (set in waybar/full.jsonc): left = player panel (music.py), right = play/pause,
middle = next track.
"""
import json
import sys
from pathlib import Path

import gi
gi.require_version("Playerctl", "2.0")
from gi.repository import GLib, Playerctl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from i18n import t  # noqa: E402  (on-screen texts, in the rice language)

MAX = 34                      # longest text in the bar (characters)
manager = Playerctl.PlayerManager()
last = None


def short(text, n):
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def current():
    """the player to show: the one playing, else the last paused one"""
    players = manager.props.players
    for p in players:
        if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING:
            return p
    return players[0] if players else None


def update(*_):
    global last
    p = current()
    out = {"text": "", "tooltip": "", "class": "stopped"}
    if p:
        try:
            title, artist = p.get_title() or "", p.get_artist() or ""
        except GLib.Error:
            title = artist = ""
        if title:
            playing = p.props.playback_status == Playerctl.PlaybackStatus.PLAYING
            line = f"{title} · {artist}" if artist else title
            out = {"text": ("󰎈 " if playing else "󰏤 ") + GLib.markup_escape_text(short(line, MAX)),
                   "tooltip": GLib.markup_escape_text(f"{title}\n{artist}\n\n"
                                                      + t("Click: player · right click: play/pause · middle click: next")),
                   "class": "playing" if playing else "paused"}
    line = json.dumps(out, ensure_ascii=False)
    if line != last:
        print(line, flush=True)
        last = line


def watch(player):
    for signal in ("playback-status", "metadata"):
        player.connect(signal, update)


def appeared(_manager, name):
    player = Playerctl.Player.new_from_name(name)
    manager.manage_player(player)
    watch(player)
    update()


manager.connect("name-appeared", appeared)
manager.connect("player-vanished", update)
for name in manager.props.player_names:
    appeared(manager, name)
update()
GLib.MainLoop().run()
