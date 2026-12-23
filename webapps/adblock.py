"""Ad and tracker blocker for the web apps (WebKit engine).

1. Peter Lowe's list of ad servers (pgl.yoyo.org, ~3,500 domains), downloaded
   on this PC then refreshed every week. It is not in the repo.
2. For YouTube, whose ads come from its own servers: youtube.css hides the
   banners, youtube.js skips video ads.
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
    if len(domains) < 500:            # an error page rather than a list: keep the old one
        raise ValueError("incomplete list")
    STORE.mkdir(parents=True, exist_ok=True)
    tmp = LIST.with_suffix(".tmp")
    tmp.write_text("\n".join(domains) + "\n")
    tmp.replace(LIST)


def refresh():
    """downloads the list if it is missing (waiting for it) or older than a week (in the background)"""
    if not LIST.exists():
        try:
            download()
        except Exception:
            return
    elif time.time() - LIST.stat().st_mtime > WEEK:
        threading.Thread(target=lambda: _quiet(download), daemon=True).start()   # used at the next launch


def _quiet(fn):
    try:
        fn()
    except Exception:
        pass


def rules(domains):
    """rules in the Safari/WebKit blocker format: one per domain, subdomains included"""
    return json.dumps([
        {"trigger": {"url-filter": r"^[^:]+://+([^:/]+\.)?" + d.replace(".", r"\.") + r"[:/]"},
         "action": {"type": "block"}}
        for d in domains if all(c.isalnum() or c in ".-" for c in d)
    ])


def setup(view, then):
    """installs the blocker on the view, then calls then() (even if it fails)"""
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
    ident = "ads-" + hashlib.sha1(source).hexdigest()[:12]    # recompiles only when the list changes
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
        except GLib.Error:            # not compiled yet: compile it once
            domains = source.decode().split()
            s.save(ident, GLib.Bytes.new(rules(domains).encode()), None, saved)

    store.load(ident, None, loaded)
    GLib.timeout_add(5000, lambda: finish() and False)     # worst case, the page opens without the blocker
