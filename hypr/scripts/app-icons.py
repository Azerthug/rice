#!/usr/bin/env python3
"""Icônes du lanceur (SUPER + Espace) aux couleurs du thème.

Pour chaque appli du lanceur, on prend son icône habituelle, on la passe en niveaux
de gris puis on la recolore en dégradé : zones sombres -> couleur « overlay » du
thème, zones claires -> couleur d'accent. La forme du logo reste reconnaissable.

Le résultat est un thème d'icônes à part, ~/.local/share/icons/Rice-apps, que seul
le lanceur (rofi/launcher.rasi) utilise : le reste du bureau garde ses icônes.
theme.sh relance ce script à chaque changement de couleurs.
"""
import configparser
import os
import shutil
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

SIZE = 96
HOME = Path.home()
OUT = HOME / ".local/share/icons/Rice-apps"
COLORS = HOME / ".local/state/rice/colors.sh"


def theme_colors():
    """Lit colors.sh (lignes « nom=valeur nom=valeur »)."""
    colors = {}
    for word in COLORS.read_text().split():
        if "=" in word:
            key, value = word.split("=", 1)
            colors[key] = value
    return colors


def app_dirs():
    """Dossiers où vivent les fichiers .desktop, le plus prioritaire d'abord."""
    data = os.environ.get("XDG_DATA_HOME", str(HOME / ".local/share"))
    dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share")
    return [Path(d) / "applications" for d in [data, *dirs.split(":")] if d]


def launcher_icons():
    """Noms d'icônes des applis visibles dans le lanceur."""
    seen, icons = set(), set()
    for folder in app_dirs():
        for desktop in sorted(folder.glob("*.desktop")):
            if desktop.name in seen:        # une copie plus prioritaire existe déjà
                continue
            seen.add(desktop.name)
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                parser.read(desktop, encoding="utf-8")
                entry = parser["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            if entry.get("NoDisplay") == "true" or entry.get("Hidden") == "true":
                continue
            icon = entry.get("Icon", "").strip()
            if icon and "/" not in icon:     # un chemin absolu ne passe pas par un thème
                icons.add(icon)
    return icons


def main():
    c = theme_colors()
    theme = Gtk.IconTheme()
    theme.set_custom_theme("Adwaita")      # cherche aussi dans hicolor (icônes des applis)
    tmp = OUT.with_name("Rice-apps.tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "apps").mkdir(parents=True)

    for name in sorted(launcher_icons()):
        info = theme.lookup_icon(name, SIZE, Gtk.IconLookupFlags.FORCE_SIZE)
        if info is None:
            continue
        try:
            info.load_icon().savev(str(tmp / "apps" / f"{name}.png"), "png", [], [])
        except Exception:
            continue
        # gris -> dégradé du thème ; la transparence (canal alpha) n'est pas touchée
        subprocess.run(["magick", tmp / "apps" / f"{name}.png", "-channel", "RGB",
                        "-colorspace", "gray", "-colorspace", "sRGB", "-auto-level",
                        "+level-colors", f"#{c['overlay']},#{c['accent']}",
                        tmp / "apps" / f"{name}.png"], check=True)

    (tmp / "index.theme").write_text(
        "[Icon Theme]\nName=Rice-apps\nComment=Icônes du lanceur aux couleurs du rice "
        "(généré par app-icons.py)\nInherits=Adwaita,hicolor\nDirectories=apps\n\n"
        f"[apps]\nSize={SIZE}\nMinSize=16\nMaxSize=512\nType=Scalable\nContext=Applications\n")
    shutil.rmtree(OUT, ignore_errors=True)
    tmp.rename(OUT)                         # remplacement d'un coup : jamais à moitié fait
    print(f"{len(list((OUT / 'apps').iterdir()))} icônes dans {OUT}")


if __name__ == "__main__":
    sys.exit(main())
