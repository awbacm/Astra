"""Тесты оформления: палитры, переключение темы/дизайна, настройки, звезда.

Tk здесь не нужен — проверяется логика, которую использует интерфейс.
"""
import tempfile
import unittest
from pathlib import Path

import logo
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


class StarTests(unittest.TestCase):
    def test_star_fits_canvas_and_has_volume(self):
        for name, pal in th.PALETTES.items():
            ops = logo.star_scene(50, 50, 30, pal)
            kinds = [op[0] for op in ops]
            self.assertIn("poly", kinds)
            self.assertIn("line", kinds)
            self.assertGreaterEqual(kinds.count("poly"), 12, f"{name}: мало граней")
            xs, ys = [], []
            for op in ops:
                if op[0] == "poly":
                    xs += op[1][0::2]
                    ys += op[1][1::2]
                elif op[0] == "line":
                    xs += op[1][0::2]
                    ys += op[1][1::2]
                elif op[0] == "oval":
                    xs += [op[1], op[3]]
                    ys += [op[2], op[4]]
            self.assertLess(min(xs), 50 - 30, f"{name}: нет тени/свечения")
            self.assertGreater(max(xs), 50 + 30, f"{name}: нет свечения")

    def test_every_facet_has_its_own_shade(self):
        # иначе теневые грани сливаются в одно пятно и звезда выглядит плоской
        for name, pal in th.PALETTES.items():
            ops = logo.star_scene(50, 50, 30, pal)
            facets = [op[2] for op in ops
                      if op[0] == "poly" and op[2] and len(op[1]) == 6]
            self.assertEqual(len(facets), 10)
            self.assertEqual(len(set(facets)), 10, f"{name}: грани без светотени")

    def test_star_contrasts_with_background(self):
        for name, pal in th.PALETTES.items():
            fills = [op[2] for op in logo.star_scene(50, 50, 30, pal)
                     if op[0] == "poly" and op[2]]
            bg = th.luminance(pal["bg"])
            best = max(abs(th.luminance(c) - bg) for c in fills)
            self.assertGreater(best, 0.25, f"{name}: звезда сливается с фоном")


if __name__ == "__main__":
    unittest.main(verbosity=2)
