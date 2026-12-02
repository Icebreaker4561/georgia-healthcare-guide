"""Ссылка на карту с главной гайда (владелец 02.12.2026: «Добавь на главную гайда ссылку на карту»).

До этого карта была только пунктом «Карта»/«Map» в шапке. Теперь на обеих главных (/ и /ru/) — карточка-ссылка
с превью рельефа сразу после «Коротко» и до таблицы «Грузия коротко»:
- одна ссылка <a class="home-map"> ведёт на /map/ (en) или /ru/karta/ (ru);
- внутри картинка-превью с alt, width, height; файл есть и весит не больше 80 КБ;
- текст называет карту и число мест на ней (столько же, сколько меток на странице карты);
- стили карточки есть в общем файле стилей, цель нажатия не меньше 44 px.
Запуск: python3 -m pytest -q tests/test_home_map_link.py
"""
import html as H
import pathlib
import re
import unittest
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
NEW = "https://guide.100doc.ge/"
HOME = {"en": ("index.html", NEW), "ru": ("ru/index.html", NEW + "ru/")}
MAP = {"en": ("map/index.html", NEW + "map/"), "ru": ("ru/karta/index.html", NEW + "ru/karta/")}
WORD = {"en": "map", "ru": "карт"}


def text(s):
    return " ".join(H.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ").split())


class HomeMapLink(unittest.TestCase):
    def card(self, lang):
        h = (ROOT / HOME[lang][0]).read_text(encoding="utf-8")
        m = re.search(r'<a class="home-map" href="([^"]+)"[^>]*>(.*?)</a>', h, re.S)
        self.assertTrue(m, f"{lang}: на главной нет карточки <a class=\"home-map\">")
        return h, m

    def test_link_goes_to_map(self):
        for lang in HOME:
            h, m = self.card(lang)
            self.assertEqual(len(re.findall(r'class="home-map"', h)), 1, lang)
            self.assertEqual(urllib.parse.urljoin(HOME[lang][1], m.group(1)), MAP[lang][1], lang)

    def test_position_after_facts_before_glance(self):
        for lang in HOME:
            h, m = self.card(lang)
            facts_end = h.find("</aside>", h.find('<aside class="box facts">'))
            glance = h.find('<section class="glance"')
            self.assertTrue(0 < facts_end < m.start() < glance, f"{lang}: карточка не между «Коротко» и таблицей")

    def test_preview_image(self):
        for lang in HOME:
            h, m = self.card(lang)
            img = re.search(r'<img [^>]*src="([^"]+)"[^>]*>', m.group(2))
            self.assertTrue(img, f"{lang}: нет картинки-превью")
            tag = img.group(0)
            for attr in ("alt", "width", "height"):
                self.assertRegex(tag, rf'\b{attr}="[^"]+"', f"{lang}: у превью нет {attr}")
            path = urllib.parse.urlparse(urllib.parse.urljoin(HOME[lang][1], img.group(1))).path.lstrip("/")
            f = ROOT / path
            self.assertTrue(f.exists(), f"{lang}: нет файла {path}")
            self.assertLessEqual(f.stat().st_size, 80 * 1024, f"{lang}: {path} больше 80 КБ")

    def test_text_names_map_and_count(self):
        for lang in HOME:
            h, m = self.card(lang)
            t = text(m.group(2))
            self.assertIn(WORD[lang], t.lower(), lang)
            mp = (ROOT / MAP[lang][0]).read_text(encoding="utf-8")
            n = len(re.findall(r'<div class="gm-slide"', mp)) or len(re.findall(r'class="gm-dir"', mp)) - 1
            self.assertGreater(n, 10, f"{lang}: не нашёл число мест на карте")
            self.assertIn(str(n), t, f"{lang}: в карточке нет числа мест {n}: «{t}»")

    def test_css(self):
        css = (ROOT / "assets/guide.css").read_text(encoding="utf-8")
        self.assertIn(".home-map{", css)
        rule = re.search(r"\.home-map\{([^}]*)\}", css).group(1)
        self.assertRegex(rule, r"min-height:\s*(4[4-9]|[5-9]\d|\d{3,})px")


if __name__ == "__main__":
    unittest.main(verbosity=1)
