"""Тесты оформления: палитры, переключение темы/дизайна, настройки.

Tk здесь не нужен — проверяется логика, которую использует интерфейс.
"""
import tempfile
import unittest
from pathlib import Path

import theme as th
from settings import load_settings, save_settings


class ThemeTests(unittest.TestCase):
    def test_mix_endpoints(self):
        self.assertEqual(th.mix("#000000", "#FFFFFF", 0), "#000000")
        self.assertEqual(th.mix("#000000", "#FFFFFF", 1), "#FFFFFF")
        self.assertEqual(th.mix("#000000", "#FFFFFF", 0.5), "#808080")

    def test_palettes_complete(self):
        self.assertEqual(set(th.PALETTES["light"]), set(th.PALETTES["dark"]))
        for name, pal in th.PALETTES.items():
            for key, value in pal.items():
                self.assertRegex(value, r"^#[0-9A-F]{6}$", f"{name}.{key}")

    def test_theme_manager_notifies(self):
        mgr = th.ThemeManager("light", "comfort")
        seen = []
        mgr.subscribe(lambda m: seen.append((m.theme, m.design)))
        self.assertTrue(mgr.set(theme="dark"))
        self.assertFalse(mgr.set(theme="dark"))
        self.assertTrue(mgr.set(design="compact"))
        self.assertTrue(mgr.toggle())
        self.assertEqual(seen, [("dark", "comfort"), ("dark", "compact"),
                                ("light", "compact")])
        self.assertEqual(mgr.pal, th.PALETTES["light"])
        self.assertEqual(mgr.m, th.DESIGNS["compact"])

    def test_unknown_values_ignored(self):
        mgr = th.ThemeManager("nope", "nope")
        self.assertEqual(mgr.theme, "light")
        self.assertEqual(mgr.design, "comfort")
        self.assertFalse(mgr.set(theme="neon"))

    def test_pick_family(self):
        self.assertEqual(th.pick_family(["DejaVu Sans", "Segoe UI"]), "Segoe UI")
        self.assertEqual(th.pick_family(["DejaVu Sans"], "dejavu sans"), "DejaVu Sans")
        self.assertEqual(th.pick_family(["Some Font"]), "Some Font")

    def test_designs_differ(self):
        self.assertGreater(th.DESIGNS["comfort"]["pad"], th.DESIGNS["compact"]["pad"])
        for key in th.DESIGNS["comfort"]["fs"]:
            self.assertIn(key, th.DESIGNS["compact"]["fs"])


class SettingsTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data" / "settings.json"
            save_settings({"theme": "dark", "design": "compact", "font": "Inter"}, path)
            self.assertEqual(load_settings(path),
                             {"theme": "dark", "design": "compact", "font": "Inter"})

    def test_defaults_when_missing_or_broken(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            self.assertEqual(load_settings(path)["theme"], "light")
            path.write_text("{ битый", encoding="utf-8")
            self.assertEqual(load_settings(path)["design"], "comfort")
            path.write_text('{"theme": "neon"}', encoding="utf-8")
            self.assertEqual(load_settings(path)["theme"], "light")


if __name__ == "__main__":
    unittest.main(verbosity=2)
