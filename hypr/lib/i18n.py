"""Rice language: every on-screen text is written in English and goes through t().

    from i18n import t
    label = t("Volume")          # "Volume", or its French translation when French is chosen

The language is stored in ~/.config/rice/lang ("en" or "fr"; English when missing).
Translations live in fr.json next to this file: {"English text": "French text"}.
A text with no translation is shown in English. Change the language with
hypr/scripts/language.sh (or "Language" in the launcher).
"""
import json
from pathlib import Path

LANG_FILE = Path.home() / ".config/rice/lang"
HERE = Path(__file__).resolve().parent


def language():
    try:
        return LANG_FILE.read_text().strip() or "en"
    except OSError:
        return "en"


def _table():
    lang = language()
    if lang == "en":
        return {}
    try:
        return json.loads((HERE / f"{lang}.json").read_text())
    except (OSError, ValueError):
        return {}


_TABLE = _table()


def t(text, **values):
    """the text in the chosen language; {names} are filled from values"""
    out = _TABLE.get(text, text)
    return out.format(**values) if values else out
