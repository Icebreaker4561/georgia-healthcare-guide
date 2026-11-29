"""Владелец 29.11.2026: «не хочу, чтобы у нас стояли прямые ссылки на конкурентов активные».

Опыт тревел-блогов и гайдов-конкурентов можно пересказывать и коротко цитировать с именем автора и названием
материала, но без кликабельной ссылки на их сайт.

Проверяет:
- список доменов конкурентов лежит в build/competitors.txt (по одному на строку), в нём есть основные блоги и агрегаторы;
- ни на одной собранной странице нет <a href> на домен из списка (включая поддомены, http/https, www);
- сборщик превращает ссылку на конкурента в простой текст: имя источника остаётся (Wander-Lush в статьях про Саирме),
  ссылки нет;
- официальные туристические сайты (georgia.travel, kutaisi.travel) конкурентами не считаются и ссылками остаются.
Запуск: python3 tests/test_no_competitor_links.py
"""
import pathlib
import re
import unittest
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "build" / "competitors.txt"
PAGES = sorted(p for p in ROOT.rglob("index.html") if ".git" not in p.parts and "node_modules" not in p.parts)
MUST_LIST = ("wander-lush.org", "caravanistan.com", "lonelyplanet.com", "tripadvisor.com", "wanderlog.com",
             "georgiantravelguide.com", "tripster.ru", "sputnik8.com", "tourister.ru", "travel.yandex.ru")
OFFICIAL = ("georgia.travel", "kutaisi.travel")


def competitors():
    rows = [l.strip().lower() for l in LIST.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r and not r.startswith("#")]


def is_comp(href, comps):
    h = (urlparse(href).hostname or "").lower()
    h = h[4:] if h.startswith("www.") else h
    return any(h == c or h.endswith("." + c) for c in comps)


class NoCompetitorLinks(unittest.TestCase):
    def test_list_exists(self):
        self.assertTrue(LIST.exists(), "нет build/competitors.txt")
        comps = competitors()
        for d in MUST_LIST:
            self.assertIn(d, comps, f"в списке конкурентов нет {d}")
        for d in OFFICIAL:
            self.assertNotIn(d, comps, f"{d} — официальный сайт, не конкурент")

    def test_no_active_links(self):
        self.assertGreater(len(PAGES), 40)
        comps = competitors()
        bad = []
        for p in PAGES:
            for href in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', p.read_text(encoding="utf-8")):
                if href.startswith("http") and is_comp(href, comps):
                    bad.append(f"{p.relative_to(ROOT)}: {href}")
        self.assertEqual(bad, [], "активные ссылки на конкурентов:\n" + "\n".join(bad[:30]))

    def test_name_kept_as_text(self):
        for rel in ("sairme/index.html", "ru/sairme/index.html"):
            h = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("Wander-Lush", h, f"{rel}: имя источника пропало вместе со ссылкой")
            self.assertNotIn("wander-lush.org", h, f"{rel}: адрес конкурента остался в странице")

    def test_official_links_stay(self):
        n = sum(len(re.findall(r'href="https?://(?:www\.)?georgia\.travel', p.read_text(encoding="utf-8"))) for p in PAGES)
        self.assertGreater(n, 10, "ссылки на georgia.travel пропали — официальные сайты не конкуренты")

    def test_builder_strips(self):
        import importlib.util, sys
        sys.path.insert(0, str(ROOT / "build"))
        spec = importlib.util.spec_from_file_location("build", ROOT / "build" / "build.py")
        b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(b)
        out = b.inline("Блог [Wander-Lush](https://wander-lush.org/x/) и [NCDC](https://www.ncdc.ge/)")
        self.assertNotIn("wander-lush.org", out)
        self.assertIn("Wander-Lush", out)
        self.assertIn('href="https://www.ncdc.ge/"', out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
