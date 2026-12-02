"""Иллюстрация в карточке места на карте видна целиком (владелец 02.12.2026: «иллюстрация обрезанная. Сделай формат
таким, чтобы иллюстрация полностью была видна»).

Иллюстрации мест квадратные. Карточка (.gm-card) показывала их в 16:10 / 16:8 / 16:6.5 с object-fit:cover — срезались
верх и низ. Теперь у .gm-card .gm-ph на всех ширинах пропорция 1/1 и нигде нет другой пропорции; разметка карточки
(и в HTML, и в JS) объявляет квадратные width/height.
Запуск: python3 -m pytest -q tests/test_map_card_photo.py
"""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import gmap  # noqa: E402
from PIL import Image  # noqa: E402


class CardPhoto(unittest.TestCase):
    def test_sources_square(self):
        imgs = {p["img"] for lang in ("en", "ru") for p in gmap.pins(lang)}
        self.assertGreater(len(imgs), 10)
        for s in imgs:
            w, h = Image.open(ROOT / s).size
            self.assertEqual(w, h, f"{s}: {w}×{h} — не квадрат, тест надо пересмотреть")

    def test_card_ratio_square_everywhere(self):
        css = (ROOT / "assets/guide.css").read_text(encoding="utf-8")
        rules = re.findall(r"\.gm-card \.gm-ph\{([^}]*)\}", css)
        self.assertTrue(rules)
        ratios = [m for r in rules for m in re.findall(r"aspect-ratio:\s*([^;]+)", r)]
        self.assertTrue(ratios, "у .gm-card .gm-ph нет aspect-ratio")
        self.assertEqual(set(x.replace(" ", "") for x in ratios), {"1/1"}, ratios)

    def test_card_markup_square(self):
        for f in ("map/index.html", "ru/karta/index.html"):
            h = (ROOT / f).read_text(encoding="utf-8")
            tags = re.findall(r'<img class="gm-ph"[^>]*>', re.search(r'id="gm-card".*?</div>', h, re.S).group(0))
            for t in tags:
                w, hh = re.search(r'width="(\d+)"', t).group(1), re.search(r'height="(\d+)"', t).group(1)
                self.assertEqual(w, hh, f"{f}: {t}")
        js = re.search(r"getElementById\('gm-card'\)\.innerHTML='<img class=\"gm-ph\"[^>]*>", gmap.JS)
        self.assertTrue(js)
        self.assertRegex(js.group(0), r'width="(\d+)" height="\1"')


if __name__ == "__main__":
    unittest.main(verbosity=1)
