"""Настройки интерфейса «Астра»: тема, дизайн, шрифт.

Хранятся рядом с данными (data/settings.json) и переживают перезапуск.
"""
from __future__ import annotations

import json
from pathlib import Path

from theme import DESIGNS, PALETTES

DEFAULT_PATH = Path("data/settings.json")
DEFAULTS = {"theme": "light", "design": "comfort", "font": ""}


def load_settings(path: Path = DEFAULT_PATH) -> dict:
    result = dict(DEFAULTS)
    path = Path(path)
    if not path.exists():
        return result
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return result
    if not isinstance(raw, dict):
        return result
    if raw.get("theme") in PALETTES:
        result["theme"] = raw["theme"]
    if raw.get("design") in DESIGNS:
        result["design"] = raw["design"]
    if isinstance(raw.get("font"), str):
        result["font"] = raw["font"]
    return result


def save_settings(settings: dict, path: Path = DEFAULT_PATH) -> None:
    payload = {key: settings.get(key, value) for key, value in DEFAULTS.items()}
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass
