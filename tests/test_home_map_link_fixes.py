"""Поправки карточки карты на главной после проверки на проде 02.12.2026.

1. Число мест по-русски согласовано: «34 места», «21 место», «25 мест» (было «34 мест»).
2. Превью у первого экрана грузится сразу: без loading="lazy" (на проде в телефоне превью оставалось пустым).
Запуск: python3 -m pytest -q tests/test_home_map_link_fixes.py
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def plural(n):
    if n % 10 == 1 and n % 100 != 11:
        return "место"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "места"
    return "мест"


class Fixes(unittest.TestCase):
    def test_ru_count_agrees(self):
        h = (ROOT / "ru/index.html").read_text(encoding="utf-8")
        card = re.search(r'<a class="home-map"[^>]*>(.*?)</a>', h, re.S).group(1)
        m = re.search(r"(\d+) (мест[оа]?)\b", re.sub(r"<[^>]+>", " ", card))
        self.assertTrue(m, card)
        self.assertEqual(m.group(2), plural(int(m.group(1))), m.group(0))

    def test_preview_not_lazy(self):
        for f in ("index.html", "ru/index.html"):
            h = (ROOT / f).read_text(encoding="utf-8")
            card = re.search(r'<a class="home-map"[^>]*>(.*?)</a>', h, re.S).group(1)
            self.assertNotIn('loading="lazy"', card, f)


if __name__ == "__main__":
    unittest.main(verbosity=1)
