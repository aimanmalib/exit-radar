"""Text lookup from exit_radar/locales/<lang>.json (no user-facing text lives in code)."""

import json
from pathlib import Path

LOCALES = Path(__file__).resolve().parent / "locales"


def available():
    return sorted(p.stem for p in LOCALES.glob("*.json"))


class Text:
    def __init__(self, lang):
        if lang not in available():
            lang = "en"
        self.lang = lang
        with open(LOCALES / f"{lang}.json", encoding="utf-8") as f:
            self.data = json.load(f)

    def get(self, key, **kw):
        node = self.data
        for part in key.split("."):
            node = node[part]
        return node.format(**kw) if kw else node
