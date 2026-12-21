"""Bloqueur de pubs et de pistage pour les web apps (moteur WebKit).

1. Liste de serveurs de pub de Peter Lowe (pgl.yoyo.org, ~3 500 domaines),
   téléchargée sur ce PC puis rafraîchie chaque semaine. Elle n'est pas dans le repo.
2. Pour YouTube, dont les pubs viennent de ses propres serveurs : youtube.css
   masque les encarts, youtube.js saute les pubs vidéo.
"""
import hashlib
import json
import threading
import time
import urllib.request
from pathlib import Path

from gi.repository import GLib, WebKit

HERE = Path(__file__).resolve().parent
STORE = Path.home() / ".local/share/rice-webapps/adblock"
LIST = STORE / "serveurs-pub.txt"
LIST_URL = ("https://pgl.yoyo.org/adservers/serverlist.php"
            "?hostformat=nohtml&showintro=0&mimetype=plaintext")
WEEK = 7 * 24 * 3600
YOUTUBE = ["https://youtube.com/*", "https://*.youtube.com/*"]


def download():
    with urllib.request.urlopen(LIST_URL, timeout=15) as r:
        text = r.read().decode()
    domains = [d.strip() for d in text.splitlines() if d.strip() and not d.startswith("#")]
    if len(domains) < 500:            # page d'erreur plutôt qu'une liste : on garde l'ancienne
        raise ValueError("liste incomplète")
    STORE.mkdir(parents=True, exist_ok=True)
    tmp = LIST.with_suffix(".tmp")
    tmp.write_text("\n".join(domains) + "\n")
    tmp.replace(LIST)


def refresh():
    """télécharge la liste si elle manque (en attendant) ou si elle a plus d'une semaine (en fond)"""
    if not LIST.exists():
        try:
            download()
        except Exception:
            return
    elif time.time() - LIST.stat().st_mtime > WEEK:
        threading.Thread(target=lambda: _quiet(download), daemon=True).start()   # servira au prochain lancement


def _quiet(fn):
    try:
        fn()
    except Exception:
        pass


def rules(domains):
    """règles au format des bloqueurs Safari/WebKit : une par domaine, sous-domaines compris"""
    return json.dumps([
        {"trigger": {"url-filter": r"^[^:]+://+([^:/]+\.)?" + d.replace(".", r"\.") + r"[:/]"},
         "action": {"type": "block"}}
        for d in domains if all(c.isalnum() or c in ".-" for c in d)
    ])


def setup(view, then):
    """installe le bloqueur sur la vue, puis appelle then() (même s'il échoue)"""
    manager = view.get_user_content_manager()
    manager.add_style_sheet(WebKit.UserStyleSheet.new(
        (HERE / "youtube.css").read_text(), WebKit.UserContentInjectedFrames.ALL_FRAMES,
        WebKit.UserStyleLevel.USER, YOUTUBE, None))
    manager.add_script(WebKit.UserScript.new(
        (HERE / "youtube.js").read_text(), WebKit.UserContentInjectedFrames.TOP_FRAME,
        WebKit.UserScriptInjectionTime.END, YOUTUBE, None))

    refresh()
    if not LIST.exists():
        then()
        return
    source = LIST.read_bytes()
    ident = "pubs-" + hashlib.sha1(source).hexdigest()[:12]    # recompile seulement si la liste change
    store = WebKit.UserContentFilterStore.new(str(STORE / "compile"))
    done = {"called": False}

    def finish(content_filter=None):
        if content_filter is not None:
            manager.add_filter(content_filter)
        if not done["called"]:
            done["called"] = True
            then()

    def saved(s, result):
        try:
            finish(s.save_finish(result))
        except GLib.Error:
            finish()

    def loaded(s, result):
        try:
            finish(s.load_finish(result))
        except GLib.Error:            # pas encore compilée : on la compile une fois
            domains = source.decode().split()
            s.save(ident, GLib.Bytes.new(rules(domains).encode()), None, saved)

    store.load(ident, None, loaded)
    GLib.timeout_add(5000, lambda: finish() and False)     # au pire, la page s'ouvre sans bloqueur
