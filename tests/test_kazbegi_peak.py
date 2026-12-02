"""Вершина Казбека не срезана (владелец 02.12.2026: «Опять картинка обрезанная»).

Исходник русской картинки вертикальный (1120×1400), квадрат вырезали из середины —
вершина упёрлась в верхний край. Квадрат должен брать верх исходника: над вершиной
остаётся полоса неба. Проверка: верхние 4 % каждой версии — небо (голубое), а не снег.
"""
import pathlib, unittest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/img/kazbegi-ru"
FILES = ["gergeti-nad-stepantsmindoy.webp", "gergeti-nad-stepantsmindoy@2x.webp", "gergeti-nad-stepantsmindoy-mob.webp"]


class KazbegiPeak(unittest.TestCase):
    def test_square(self):
        for f in FILES:
            w, h = Image.open(DIR / f).size
            self.assertEqual(w, h, f)

    def test_sky_above_peak(self):
        for f in FILES:
            im = Image.open(DIR / f).convert("RGB")
            w, h = im.size
            band = im.crop((int(w * .35), 0, int(w * .65), max(2, int(h * .04)))).resize((30, 4))
            snowy = sum(1 for r, g, b in band.getdata() if r > 200 and g > 200 and b > 200)
            self.assertLess(snowy, 6, f"{f}: снег у верхнего края — вершина срезана")


if __name__ == "__main__":
    unittest.main()
