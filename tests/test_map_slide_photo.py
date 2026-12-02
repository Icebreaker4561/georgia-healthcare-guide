"""Карусель под картой тоже без обрезки (владелец 02.12.2026: «Да, сделай карусель тоже квадратной»).

У .gm-slide .gm-ph на всех ширинах пропорция 1/1 и никакой другой; у картинок слайдов в разметке width = height.
Запуск: python3 -m pytest -q tests/test_map_slide_photo.py
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class SlidePhoto(unittest.TestCase):
    def test_ratio_square_everywhere(self):
        css = (ROOT / "assets/guide.css").read_text(encoding="utf-8")
        rules = re.findall(r"\.gm-slide \.gm-ph\{([^}]*)\}", css)
        ratios = [m.replace(" ", "") for r in rules for m in re.findall(r"aspect-ratio:\s*([^;]+)", r)]
        self.assertTrue(ratios)
        self.assertEqual(set(ratios), {"1/1"}, ratios)

    def test_markup_square(self):
        for f in ("map/index.html", "ru/karta/index.html"):
            h = (ROOT / f).read_text(encoding="utf-8")
            tags = re.findall(r'<div class="gm-slide"[^>]*><img class="gm-ph"[^>]*>', h)
            self.assertGreater(len(tags), 10, f)
            for t in tags:
                self.assertRegex(t, r'width="(\d+)" height="\1"', f"{f}: {t[:120]}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
