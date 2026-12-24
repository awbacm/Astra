"""Цветовые палитры, метрики дизайна и переключение темы.

Модуль не зависит от Tk, поэтому его легко тестировать.
Палитра сохранена исходной: красная звезда + нейтральный фон.
"""
from __future__ import annotations

# Порядок предпочтения шрифтов: берётся первый установленный в системе.
FONT_STACK = (
    "Inter",
    "Manrope",
    "Segoe UI",
    "SF Pro Text",
    "Roboto",
    "Noto Sans",
    "Helvetica Neue",
    "Arial",
    "DejaVu Sans",
)

PALETTES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#F5F1ED",
        "surface": "#FFFFFF",
        "surface_alt": "#EDE8E3",
        "surface_hi": "#FAF8F6",
        "border": "#E2DAD3",
        "border_strong": "#C9BEB5",
        "text": "#1C1714",
        "text_dim": "#4B423C",
        "muted": "#8B7F77",
        "accent": "#CB3527",
        "accent_hover": "#B52C1F",
        "accent_press": "#9C2418",
        "accent_soft": "#FAE8E5",
        "accent_ink": "#FFFFFF",
        "danger": "#B0261B",
        "star_base": "#C22E22",
        "star_hi": "#FF8271",
        "star_lo": "#7C150F",
        "star_glow": "#E0503F",
        "shadow": "#2A211D",
        "selection": "#F3C7C1",
    },
    "dark": {
        "bg": "#131010",
        "surface": "#1D1917",
        "surface_alt": "#282220",
        "surface_hi": "#241F1D",
        "border": "#332C29",
        "border_strong": "#4C423D",
        "text": "#F7F2EE",
        "text_dim": "#CFC4BC",
        "muted": "#95897F",
        "accent": "#FF5A4A",
        "accent_hover": "#FF7466",
        "accent_press": "#E2483A",
        "accent_soft": "#3A1E1B",
        "accent_ink": "#1A0D0B",
        "danger": "#FF6B5B",
        "star_base": "#E04232",
        "star_hi": "#FFB7AA",
        "star_lo": "#5A0E0A",
        "star_glow": "#FF6A57",
        "shadow": "#000000",
        "selection": "#5A2A26",
    },
}

# Дизайн-пресеты: меняют плотность и размеры шрифтов (переключаются на лету).
DESIGNS: dict[str, dict] = {
    "comfort": {
        "label": "Комфорт",
        "pad": 24,
        "card_pad": 15,
        "gap": 12,
        "star_radius": 23,
        "fs": {
            "wordmark": 24,
            "tagline": 8,
            "h1": 13,
            "body": 11,
            "small": 10,
            "micro": 8,
            "input": 11,
        },
    },
    "compact": {
        "label": "Компакт",
        "pad": 16,
        "card_pad": 10,
        "gap": 8,
        "star_radius": 19,
        "fs": {
            "wordmark": 20,
            "tagline": 8,
            "h1": 12,
            "body": 10,
            "small": 9,
            "micro": 8,
            "input": 10,
        },
    },
}

THEME_LABELS = {"light": "Светлая", "dark": "Тёмная"}
TOGGLE = {"light": "dark", "dark": "light"}


# --- работа с цветом -------------------------------------------------------

def hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, int(round(v)))) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def mix(color_a: str, color_b: str, t: float) -> str:
    """Смешивает цвета: t=0 -> color_a, t=1 -> color_b."""
    t = max(0.0, min(1.0, t))
    ra, ga, ba = hex_to_rgb(color_a)
    rb, gb, bb = hex_to_rgb(color_b)
    return rgb_to_hex((ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t))


def luminance(color: str) -> float:
    r, g, b = hex_to_rgb(color)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def palette(name: str) -> dict[str, str]:
    return dict(PALETTES.get(name, PALETTES["light"]))


def pick_family(available: list[str], preferred: str = "") -> str:
    """Выбирает шрифт: явно заданный, иначе первый доступный из FONT_STACK."""
    lookup = {name.lower(): name for name in available}
    if preferred and preferred.lower() in lookup:
        return lookup[preferred.lower()]
    for candidate in FONT_STACK:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]
    return available[0] if available else "TkDefaultFont"


# --- менеджер темы ---------------------------------------------------------

class ThemeManager:
    """Единственный источник правды о теме и дизайне.

    Все виджеты подписываются на изменения, поэтому переключение темы
    обновляет весь интерфейс, а не только часть (старая ошибка).
    """

    def __init__(self, theme: str = "light", design: str = "comfort") -> None:
        self.theme = theme if theme in PALETTES else "light"
        self.design = design if design in DESIGNS else "comfort"
        self.pal: dict[str, str] = PALETTES[self.theme]
        self.m: dict = DESIGNS[self.design]
        self._listeners: list = []

    def subscribe(self, callback) -> None:
        self._listeners.append(callback)

    def set(self, theme: str | None = None, design: str | None = None) -> bool:
        changed = False
        if theme is not None and theme in PALETTES and theme != self.theme:
            self.theme = theme
            self.pal = PALETTES[theme]
            changed = True
        if design is not None and design in DESIGNS and design != self.design:
            self.design = design
            self.m = DESIGNS[design]
            changed = True
        if changed:
            self._notify()
        return changed

    def toggle(self) -> bool:
        return self.set(theme=TOGGLE[self.theme])

    def _notify(self) -> None:
        for callback in list(self._listeners):
            callback(self)
