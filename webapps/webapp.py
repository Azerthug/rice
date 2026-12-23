#!/usr/bin/env python3
"""Ouvre un site dans sa propre fenêtre, comme une appli.

    webapp.py NOM ADRESSE        ex. webapp.py duolingo https://www.duolingo.com

La connexion est gardée dans ~/.local/share/rice-webapps/NOM. Les liens vers
d'autres sites s'ouvrent dans le navigateur habituel. Les pubs sont bloquées
(voir adblock.py) ; pour une appli sans bloqueur : RICE_NO_ADBLOCK=1 webapp.py …
Si un site refuse le navigateur (Outlook…) : RICE_WEBAPP_UA=safari webapp.py …
"""
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import gi
gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")
from gi.repository import Adw, Gio, Gtk, WebKit

import adblock

NAME, URL = sys.argv[1], sys.argv[2]
HOME_SITE = urlparse(URL).hostname.removeprefix("www.")
DATA = Path.home() / ".local/share/rice-webapps" / NAME


def same_site(uri):
    host = (urlparse(uri).hostname or "").removeprefix("www.")
    return host == HOME_SITE or host.endswith("." + HOME_SITE)


# Pages de connexion « Se connecter avec… » : elles s'ouvrent en pop-up et
# doivent rester liées à l'appli pour lui renvoyer le résultat.
LOGIN_SITES = ("accounts.google.com", "appleid.apple.com", "facebook.com",
               "login.live.com", "login.microsoftonline.com", "twitter.com", "x.com")


def login_popup(uri):
    host = (urlparse(uri).hostname or "").removeprefix("www.")
    return any(host == s or host.endswith("." + s) for s in LOGIN_SITES)


def open_outside(uri):
    Gtk.UriLauncher.new(uri).launch(None, None, None, None)


def on_decide(view, decision, kind):
    if kind == WebKit.PolicyDecisionType.NEW_WINDOW_ACTION:
        uri = decision.get_navigation_action().get_request().get_uri()
        if login_popup(uri):
            return False                 # laisse WebKit créer la pop-up (voir on_create)
        if same_site(uri):
            view.load_uri(uri)           # reste dans la fenêtre
        else:
            open_outside(uri)
        decision.ignore()
        return True
    if kind == WebKit.PolicyDecisionType.NAVIGATION_ACTION:
        action = decision.get_navigation_action()
        uri = action.get_request().get_uri()
        # Un clic vers un autre site part dans le navigateur ; les redirections
        # (connexion Google, Apple…) restent ici pour que la connexion marche.
        # Les pages de connexion restent ici aussi (« Se connecter » de YouTube mène à Google).
        if action.is_user_gesture() and uri.startswith("http") and not same_site(uri) \
                and not login_popup(uri) \
                and action.get_navigation_type() == WebKit.NavigationType.LINK_CLICKED:
            open_outside(uri)
            decision.ignore()
            return True
    return False


def on_permission(view, request):
    # Micro (exercices de prononciation) : seulement pour le site lui-même
    # Notifications (messages WhatsApp…) : seulement pour le site lui-même
    if isinstance(request, (WebKit.UserMediaPermissionRequest, WebKit.NotificationPermissionRequest)) \
            and same_site(view.get_uri() or ""):
        request.allow()
    else:
        request.deny()
    return True


def activate(app):
    DATA.mkdir(parents=True, exist_ok=True)
    session = WebKit.NetworkSession.new(str(DATA / "data"), str(DATA / "cache"))
    session.get_cookie_manager().set_persistent_storage(
        str(DATA / "cookies.sqlite"), WebKit.CookiePersistentStorage.SQLITE)
    view = WebKit.WebView(network_session=session)
    settings = view.get_settings()
    settings.set_enable_media_stream(True)
    settings.set_enable_developer_extras(False)
    # WebKit sous Linux se présente comme « Safari sous Linux », que certains sites
    # ne connaissent pas (Outlook passe alors à une version supprimée). Safari sur
    # Mac utilise le même moteur : se présenter ainsi ne change rien d'autre.
    if os.environ.get("RICE_WEBAPP_UA") == "safari":
        settings.set_user_agent("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                                "(KHTML, like Gecko) Version/18.5 Safari/605.1.15")
    view.connect("decide-policy", on_decide)
    view.connect("permission-request", on_permission)
    view.connect("notify::title", lambda v, _: win.set_title(v.get_title() or NAME.capitalize()))

    def on_create(parent, action):
        # Pop-up de connexion : même session que l'appli, fermée par la page elle-même
        popup = WebKit.WebView(related_view=parent)
        pwin = Adw.ApplicationWindow(application=app, transient_for=win, title="Connexion",
                                     default_width=520, default_height=720)
        pwin.set_content(popup)
        popup.connect("ready-to-show", lambda *_: pwin.present())
        popup.connect("close", lambda *_: pwin.destroy())
        popup.connect("notify::title", lambda v, _: pwin.set_title(v.get_title() or "Connexion"))
        return popup
    view.connect("create", on_create)

    win = Adw.ApplicationWindow(application=app, title=NAME.capitalize(), default_width=1100, default_height=760)
    win.set_content(view)
    # Ctrl+R recharge, Alt+← revient en arrière
    keys = Gtk.ShortcutController()
    keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>r"),
                                       Gtk.CallbackAction.new(lambda *_: view.reload() or True)))
    keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Alt>Left"),
                                       Gtk.CallbackAction.new(lambda *_: view.go_back() or True)))
    win.add_controller(keys)
    win.present()
    if os.environ.get("RICE_NO_ADBLOCK"):
        view.load_uri(URL)
    else:
        adblock.setup(view, then=lambda: view.load_uri(URL))


app = Adw.Application(application_id=f"rice.webapp.{NAME}", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
app.connect("activate", activate)
app.run([sys.argv[0]])
