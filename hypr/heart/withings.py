#!/usr/bin/env python3
"""Pouls de la ScanWatch, lu chez Withings, pour faire battre le fond d'écran (heartbeat.sh).

    withings.py login    connexion à ton compte Withings (une seule fois)
    withings.py bpm      affiche le dernier pouls connu et son heure
    withings.py watch    toutes les 10 min, cale le fond sur le dernier pouls (lancé par Hyprland)

Identifiants de l'appli Withings : ~/.config/rice/withings.json (jamais dans le repo)
    { "client_id": "…", "client_secret": "…", "redirect_uri": "https://…" }
Jetons d'accès : ~/.local/state/rice/withings-token.json
"""
import json
import os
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
EVERY = 600                     # Withings demande au plus une requête toutes les 10 min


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
        raise Error(f"Withings a répondu {data.get('status')} ({params.get('action')})")
    return data["body"]


def conf():
    if not CONF.exists():
        raise Error(f"identifiants manquants : {CONF}")
    return json.loads(CONF.read_text())


def store(body):
    body["expires_at"] = time.time() + int(body.get("expires_in", 10800))
    save(TOKEN, body)
    return body


def access_token():
    if not TOKEN.exists():
        raise Error("pas encore connecté : lance « withings.py login »")
    tok = json.loads(TOKEN.read_text())
    if time.time() > tok["expires_at"] - 300:         # renouvelé avant les 3 h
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
    print("Connecte-toi dans le navigateur, puis copie l'adresse de la page d'arrivée (même en 404).")
    print(url, flush=True)
    subprocess.run(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Le code n'est valable que 30 s : on surveille le presse-papiers pour l'utiliser aussitôt
    for _ in range(3000):
        clip = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True).stdout.strip()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(clip).query)
        if q.get("state") == [state] and q.get("code"):
            store(post(f"{API}/v2/oauth2", {
                "action": "requesttoken", "grant_type": "authorization_code",
                "client_id": c["client_id"], "client_secret": c["client_secret"],
                "code": q["code"][0], "redirect_uri": c["redirect_uri"]}))
            subprocess.run(["wl-copy", "--clear"])
            subprocess.run(["notify-send", "Withings", "Connecté : ton pouls va faire battre le fond"])
            print("Connecté.")
            return
        time.sleep(0.2)
    raise Error("aucune adresse copiée en 10 minutes")


def latest():
    """(bpm, heure) du dernier pouls mesuré dans les 24 dernières heures"""
    token = access_token()
    now = int(time.time())
    best = None
    body = post(f"{API}/v2/measure", {"action": "getintradayactivity", "startdate": now - 86400,
                                      "enddate": now, "data_fields": "heart_rate"}, token)
    for ts, v in (body.get("series") or {}).items():
        if v.get("heart_rate") and (best is None or int(ts) > best[1]):
            best = (int(v["heart_rate"]), int(ts))
    if best is None:                                  # mesures ponctuelles (type 11 : pouls)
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
            if "login" in str(e) or "manquants" in str(e):
                return                                # rien à faire tant qu'on n'est pas connecté
        except OSError as e:                          # pas de réseau : on réessaiera
            print(e, file=sys.stderr, flush=True)
        time.sleep(EVERY)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "login":
            login()
        elif cmd == "bpm":
            got = latest()
            print(f"{got[0]} BPM à {time.strftime('%H:%M', time.localtime(got[1]))}" if got
                  else "aucun pouls dans les 24 dernières heures")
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
