#!/usr/bin/env python3
"""ScanWatch pulse, read from Withings, to make the wallpaper beat (heartbeat.sh).

    withings.py login    connects to your Withings account (only once)
    withings.py bpm      shows the last known pulse and its time
    withings.py watch    every 10 min, syncs the wallpaper to the last pulse (started by Hyprland)

Withings app credentials: ~/.config/rice/withings.json (never in the repo)
    { "client_id": "…", "client_secret": "…", "redirect_uri": "https://…" }
Access tokens: ~/.local/state/rice/withings-token.json
"""
import json
import secrets
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

CONF = Path.home() / ".config/rice/withings.json"
TOKEN = Path.home() / ".local/state/rice/withings-token.json"
HEARTBEAT = Path(__file__).resolve().parent.parent / "scripts/heartbeat.sh"
API = "https://wbsapi.withings.net"
EVERY = 600                     # Withings asks for at most one request every 10 min


class Error(Exception):
    pass


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.chmod(0o600)
    tmp.replace(path)


def post(url, params, token=None):
    req = urllib.request.Request(url, urllib.parse.urlencode(params).encode())
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    if data.get("status") != 0:
        raise Error(f"Withings answered {data.get('status')} ({params.get('action')})")
    return data["body"]


def conf():
    if not CONF.exists():
        raise Error(f"missing credentials: {CONF}")
    return json.loads(CONF.read_text())


def store(body):
    body["expires_at"] = time.time() + int(body.get("expires_in", 10800))
    save(TOKEN, body)
    return body


def access_token():
    if not TOKEN.exists():
        raise Error("not connected yet: run \"withings.py login\"")
    tok = json.loads(TOKEN.read_text())
    if time.time() > tok["expires_at"] - 300:         # renewed before the 3 h are up
        c = conf()
        tok = store(post(f"{API}/v2/oauth2", {
            "action": "requesttoken", "grant_type": "refresh_token",
            "client_id": c["client_id"], "client_secret": c["client_secret"],
            "refresh_token": tok["refresh_token"]}))
    return tok["access_token"]


def login():
    c = conf()
    state = secrets.token_urlsafe(16)
    url = "https://account.withings.com/oauth2_user/authorize2?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": c["client_id"], "state": state,
        "scope": "user.info,user.metrics,user.activity", "redirect_uri": c["redirect_uri"]})
    print("Log in in the browser, then copy the address of the page you land on (even if it's a 404).")
    print(url, flush=True)
    subprocess.run(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # The code is only valid for 30 s: watch the clipboard to use it right away
    for _ in range(3000):
        clip = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True).stdout.strip()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(clip).query)
        if q.get("state") == [state] and q.get("code"):
            store(post(f"{API}/v2/oauth2", {
                "action": "requesttoken", "grant_type": "authorization_code",
                "client_id": c["client_id"], "client_secret": c["client_secret"],
                "code": q["code"][0], "redirect_uri": c["redirect_uri"]}))
            subprocess.run(["wl-copy", "--clear"])
            subprocess.run(["notify-send", "Withings", "Connected: your pulse will make the wallpaper beat"])
            print("Connected.")
            return
        time.sleep(0.2)
    raise Error("no address copied in 10 minutes")


def latest():
    """(bpm, time) of the last pulse measured in the last 24 hours"""
    token = access_token()
    now = int(time.time())
    best = None
    body = post(f"{API}/v2/measure", {"action": "getintradayactivity", "startdate": now - 86400,
                                      "enddate": now, "data_fields": "heart_rate"}, token)
    for ts, v in (body.get("series") or {}).items():
        if v.get("heart_rate") and (best is None or int(ts) > best[1]):
            best = (int(v["heart_rate"]), int(ts))
    if best is None:                                  # spot measurements (type 11: pulse)
        body = post(f"{API}/measure", {"action": "getmeas", "meastype": 11, "category": 1,
                                       "startdate": now - 86400, "enddate": now}, token)
        for g in body.get("measuregrps", []):
            for m in g["measures"]:
                if m["type"] == 11 and (best is None or g["date"] > best[1]):
                    best = (round(m["value"] * 10 ** m["unit"]), g["date"])
    return best


def watch():
    last = None
    while True:
        try:
            got = latest()
            if got and got != last:
                subprocess.run([str(HEARTBEAT), str(got[0])])
                last = got
        except Error as e:
            print(e, file=sys.stderr, flush=True)
            if "login" in str(e) or "missing credentials" in str(e):
                return                                # nothing to do while not connected
        except OSError as e:                          # no network: try again later
            print(e, file=sys.stderr, flush=True)
        time.sleep(EVERY)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "login":
            login()
        elif cmd == "bpm":
            got = latest()
            print(f"{got[0]} BPM at {time.strftime('%H:%M', time.localtime(got[1]))}" if got
                  else "no pulse in the last 24 hours")
        elif cmd == "watch":
            watch()
        else:
            print(__doc__.strip())
            return 2
    except Error as e:
        print(f"withings : {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
