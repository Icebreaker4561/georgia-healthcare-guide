"""Раскладка карты на компьютере (владелец 30.11.2026: «на десктопе верстка просто ужасная»).

Было: страницу зажимала общая колонка сайта 1120 px — карта 628×352, справа колонка
карточка+список вдвое выше карты, под картой пусто.
Стало: страница карты шире общей колонки, правая колонка не выше карты (список
прокручивается внутри), высота карты растёт с экраном.
"""
import pathlib, re, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build"))
import gmap  # noqa: E402

PAGES = {"ru": ROOT / "ru/karta/index.html", "en": ROOT / "map/index.html"}


def media(css, cond):
    """Тело всех блоков @media с условием cond."""
    out = []
    for m in re.finditer(r"@media\s*\(([^)]*)\)\s*\{", css):
        if m.group(1).replace(" ", "") != cond:
            continue
        i, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end():i - 1])
    return "\n".join(out)


class MapDesktop(unittest.TestCase):
    def test_main_marked_as_map(self):
        for lang, p in PAGES.items():
            html = p.read_text()
            self.assertRegex(html, r'<main id="main" class="page map"', lang)

    def test_map_page_wider_than_site_column(self):
        m = re.search(r"\.page\.map\{[^}]*max-width:(\d+)px", gmap.CSS)
        self.assertTrue(m, "нет .page.map{max-width:…}")
        self.assertGreaterEqual(int(m.group(1)), 1400)

    def test_desktop_side_not_taller_than_map(self):
        d = media(gmap.CSS, "min-width:1000px")
        self.assertRegex(d, r"\.gm-side\{[^}]*contain:size", "правая колонка не должна задавать высоту ряда")

    def test_desktop_rail_under_map_no_side_list(self):
        """Владелец 30.11.2026 «Да, заменить»: на компьютере карусель карточек под картой, списка справа нет."""
        d = media(gmap.CSS, "min-width:1000px")
        self.assertRegex(d, r"\.gm-rail\{[^}]*display:flex", "карусель видна на компьютере")
        self.assertRegex(d, r"\.gm-list\{[^}]*display:none", "списка справа нет")
        self.assertNotRegex(media(gmap.CSS, "max-width:999px"), r"\.gm-rail\{[^}]*display:flex",
                            "карусель — общая для всех экранов, не только телефонов")
        for lang, p in PAGES.items():
            html = p.read_text()
            col = html.split('class="gm-col"', 1)[1].split('class="gm-side"', 1)[0]
            self.assertIn('id="gm-rail"', col, f"{lang}: карусель в колонке карты")
            self.assertRegex(col, r'id="gm-prev"[^>]*aria-label="[^"]+"', f"{lang}: стрелка назад")
            self.assertRegex(col, r'id="gm-next"[^>]*aria-label="[^"]+"', f"{lang}: стрелка вперёд")

    def test_desktop_map_height_grows_with_screen(self):
        d = media(gmap.CSS, "min-width:1000px")
        self.assertRegex(d, r"\.gm-box\{[^}]*height:clamp\(", "высота карты на компьютере — от высоты экрана")

    def test_mobile_untouched(self):
        m = media(gmap.CSS, "max-width:767px")
        self.assertIn(".gm-box{aspect-ratio:4/3.2", m)


if __name__ == "__main__":
    unittest.main()
