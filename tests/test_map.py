"""Карта достопримечательностей (владелец 29.11.2026: «Окей, давай выкатывай» — прототип с рельефом,
content/microsite-healthcare-guide/map-prototype в SEO_Vasiliy).

Страницы: /map/ (en) и /ru/karta/ (ru), шаблон сайта (шапка, меню, подвал), своя основная часть.
Данные карты собираются при сборке из шапок статей — карта обновляется сама:
  geo: <широта>, <долгота>        — точка места;
  map_cat: city|mount|sea|nature|hist — тип метки (только у «главной» статьи точки);
  map_note: одна фраза для карточки;
  map_name: подпись метки (если nav не подходит);
  статья с geo без map_cat ложится на точку с тем же geo (её ссылка добавляется в карточку);
  map: no — у статьи с region нет точки (винные регионы).
Каждая статья с region обязана иметь geo или map: no — так новая статья конвейера не пропадёт с карты.

Запуск: python3 tests/test_map.py
"""
import json
import math
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
SITE = json.loads((ROOT / "build" / "site.json").read_text(encoding="utf-8"))
BASE = SITE["base"]
MAP = {"en": ROOT / "map" / "index.html", "ru": ROOT / "ru" / "karta" / "index.html"}
MAP_URL = {"en": BASE + "map/", "ru": BASE + "ru/karta/"}
CATS = {"city", "mount", "sea", "nature", "hist"}

# Сверка 29.11.2026: координаты en/ru Википедии и Викиданных (пара → широта, долгота). Допуск 5 км — от опечаток.
REF = {
    "tbilisi": (41.7225, 44.7925), "batumi": (41.6458, 41.6417), "kutaisi": (42.2679, 42.7006),
    "mtskheta": (41.8464, 44.7194), "gori": (41.9842, 44.1158), "borjomi": (41.8389, 43.3792),
    "bakuriani": (41.75, 43.5333), "sighnaghi": (41.6186, 45.9217), "telavi": (41.9167, 45.4833),
    "kazbegi": (42.6575, 44.6453), "gudauri-altitude": (42.4758, 44.4786), "ananuri": (42.1636, 44.7039),
    "svaneti": (43.0456, 42.7297), "vardzia": (41.3728, 43.2575), "samtskhe": (41.6389, 42.9861),
    "abastumani": (41.7563, 42.8282), "uplistsikhe": (41.9667, 44.2075), "david-gareja": (41.4473, 45.3765),
    "tskaltubo": (42.3264, 42.6006), "martvili-canyon": (42.4572, 42.3769), "dashbashi": (41.5766, 44.1299),
    "chiatura": (42.2903, 43.2819), "katskhi": (42.2875, 43.2156), "sachkhere": (42.3389, 43.4039),
    "sairme": (41.9053, 42.7442), "zugdidi": (42.5083, 41.8667), "anaklia": (42.3936, 41.5692),
    "ureki": (41.9969, 41.7781), "khevsureti": (42.6583, 45.1569), "tusheti": (42.3789, 45.63),
}


def front(p):
    m = re.match(r"---\n(.*?)\n---\n", (ROOT / p["src"]).read_text(encoding="utf-8"), re.S)
    return {k.strip(): v.strip().strip('"') for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)}


def geo(p):
    g = front(p).get("geo")
    return tuple(float(x) for x in g.split(",")) if g else None


def km(a, b):
    dy = (a[0] - b[0]) * 111.32
    dx = (a[1] - b[1]) * 111.32 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def page_url(p):
    return BASE + ("" if p["lang"] == "en" else "ru/") + p["slug"] + "/"


def map_data(lang):
    h = MAP[lang].read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="gm-data">(.*?)</script>', h, re.S)
    return h, json.loads(m.group(1))


class MapSources(unittest.TestCase):
    def test_reference_places_have_geo_both_langs(self):
        for pair, ref in REF.items():
            ps = [p for p in SITE["pages"] if p.get("pair") == pair]
            self.assertEqual(sorted(p["lang"] for p in ps), ["en", "ru"], pair)
            for p in ps:
                f = front(p)
                self.assertTrue(f.get("geo"), f"{p['src']}: нет geo")
                self.assertIn(f.get("map_cat"), CATS, f"{p['src']}: map_cat")
                self.assertLess(km(geo(p), ref), 5, f"{p['src']}: geo дальше 5 км от Википедии")

    def test_every_region_page_on_map_or_opted_out(self):
        for p in SITE["pages"]:
            f = front(p)
            if f.get("region"):
                self.assertTrue(f.get("geo") or f.get("map") == "no", f"{p['src']}: region без geo и без map: no")

    def test_note_short_sentence(self):
        for p in SITE["pages"]:
            f = front(p)
            if f.get("map_cat"):
                n = f.get("map_note", "")
                self.assertTrue(20 <= len(n) <= 110, f"{p['src']}: map_note {len(n)} знаков")
                self.assertTrue(n.endswith("."), f"{p['src']}: map_note без точки")

    def test_inside_georgia(self):
        import gmap
        border = json.loads((ROOT / "build" / "map-border.json").read_text(encoding="utf-8"))

        def inside(x, y, ring):
            c = False
            for i in range(len(ring)):
                (x1, y1), (x2, y2) = ring[i - 1], ring[i]
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    c = not c
            return c
        for p in SITE["pages"]:
            g = geo(p)
            if g:
                x, y = gmap.to_xy(g[0], g[1])
                self.assertTrue(any(inside(x, y, r) for r in border), f"{p['src']}: точка вне Грузии")

    def test_same_geo_both_langs(self):
        for p in SITE["pages"]:
            if geo(p):
                for q in SITE["pages"]:
                    if q is not p and p.get("pair") and q.get("pair") == p.get("pair"):
                        self.assertEqual(geo(p), geo(q), p["src"])


class MapPages(unittest.TestCase):
    def test_pages_built_and_in_sitemap(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for lang in ("en", "ru"):
            self.assertTrue(MAP[lang].exists(), MAP[lang])
            self.assertIn(f"<loc>{MAP_URL[lang]}</loc>", sm)

    def test_head_and_hreflang(self):
        for lang in ("en", "ru"):
            h = MAP[lang].read_text(encoding="utf-8")
            self.assertIn(f'<link rel="canonical" href="{MAP_URL[lang]}">', h)
            for L in ("en", "ru"):
                self.assertIn(f'<link rel="alternate" hreflang="{L}" href="{MAP_URL[L]}">', h)
            self.assertEqual(len(re.findall(r"<h1[ >]", h)), 1)
        self.assertIn("Достопримечательности Грузии на карте", MAP["ru"].read_text(encoding="utf-8"))

    def test_no_articles_wording(self):
        # владелец 29.11.2026: «Не надо там писать про статьи»
        vis = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", MAP["ru"].read_text(encoding="utf-8"), flags=re.S)
        main = re.search(r'<main id="main".*?</main>', vis, re.S).group(0)
        self.assertNotRegex(re.sub(r"<[^>]+>", " ", main).lower(), r"стат(ья|ьи|ей|ью)")

    def test_every_geo_page_on_its_map(self):
        for lang in ("en", "ru"):
            h, data = map_data(lang)
            links = {u for pin in data for u in [l["url"] for l in pin["links"]]}
            pins = [p for p in SITE["pages"] if p["lang"] == lang and front(p).get("map_cat")]
            self.assertEqual(len(data), len(pins), lang)
            for p in SITE["pages"]:
                if p["lang"] == lang and geo(p):
                    self.assertIn(page_url(p), links, p["src"])
                    self.assertIn(f'href="{page_url(p)}"', h, f"ссылка в HTML (без скрипта): {p['src']}")

    def test_pin_fields(self):
        for lang in ("en", "ru"):
            _, data = map_data(lang)
            for pin in data:
                self.assertIn(pin["cat"], CATS)
                self.assertTrue(pin["name"] and pin["note"])
                img = ROOT / pin["img"].split("assets/", 1)[1].join(["assets/", ""])
                self.assertTrue(img.exists(), f"фото {pin['img']}")
                self.assertTrue(-60 < pin["x"] < 1060 and -40 < pin["y"] < 600, pin["name"])

    def test_route_and_more_links(self):
        for lang, more in (("en", "Read more"), ("ru", "Подробнее")):
            h = MAP[lang].read_text(encoding="utf-8")
            self.assertIn("https://www.google.com/maps/dir/?api=1&amp;destination=", h)
            self.assertIn(more, h)

    def test_relief_and_attribution(self):
        relief = ROOT / "assets" / "img" / "map" / "relief.webp"
        self.assertTrue(relief.exists())
        self.assertLess(relief.stat().st_size, 600_000)
        for lang in ("en", "ru"):
            h = MAP[lang].read_text(encoding="utf-8")
            self.assertIn("assets/img/map/relief.webp", h)
            for s in ("geoBoundaries", "CC BY-SA", "Terrain Tiles"):
                self.assertIn(s, h, f"{lang}: подпись источника {s}")

    def test_json_ld_places(self):
        for lang in ("en", "ru"):
            h, data = map_data(lang)
            lds = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)]
            lst = next(x for x in lds if x.get("@type") == "ItemList")
            self.assertEqual(lst["numberOfItems"], len(data))
            for it in lst["itemListElement"]:
                self.assertEqual(it["item"]["@type"], "TouristAttraction")
                self.assertIn("latitude", it["item"]["geo"])

    def test_menu_links_map(self):
        for p in sorted(x for x in ROOT.rglob("index.html") if ".git" not in x.parts):
            h = p.read_text(encoding="utf-8")
            lang = re.search(r'<html lang="(\w+)"', h).group(1)
            nav = re.search(r'<nav class="menu".*?</nav>', h, re.S).group(0)
            label = "Карта" if lang == "ru" else "Map"
            m = re.search(r'<a class="mlink" href="([^"]+)"[^>]*>([^<]+)</a>', nav)
            self.assertTrue(m, f"{p}: нет пункта «{label}» в меню")
            self.assertEqual(m.group(2), label)
            target = (p.parent / m.group(1)).resolve() / "index.html"
            self.assertEqual(target, MAP[lang].resolve(), str(p))

    def test_css_namespaced(self):
        import gmap
        css = re.sub(r"/\*.*?\*/", "", gmap.CSS, flags=re.S)
        css = re.sub(r"@media[^{]*\{", "", css)
        for sel in re.findall(r"([^{}]+)\{[^{}]*\}", css):
            for s in sel.split(","):
                s = s.strip()
                if s and not s.startswith(("from", "to", "@")):
                    # .page.map — расширение страницы карты на компьютере; владелец 30.11.2026 «Разрешить .page.map»
                    self.assertTrue(s.startswith((".gm", ".mlink", ".mbar .mlink")) or s == ".page.map", f"селектор без префикса gm: {s}")


class MapAutoUpdate(unittest.TestCase):
    def test_new_page_adds_pin_and_same_geo_merges(self):
        import gmap
        base = [p for p in SITE["pages"] if p["lang"] == "ru" and front(p).get("map_cat")]
        n = len(gmap.pins("ru"))
        fake_new = {"lang": "ru", "slug": "kobuleti", "key": "kobuleti", "_front": {
            "geo": "41.8214, 41.7753", "map_cat": "sea", "map_note": "Курорт с длинным пляжем к северу от Батуми.",
            "nav": "Кобулети"}}
        tb = front(next(p for p in base if p["slug"] == "tbilisi"))
        fake_same = {"lang": "ru", "slug": "tbilisskie-bani", "key": "x", "_front": {"geo": tb["geo"], "nav": "Бани"}}
        pins = gmap.pins("ru", extra=[fake_new, fake_same])
        self.assertEqual(len(pins), n + 1)
        tbp = next(p for p in pins if p["links"][0]["url"].endswith("/ru/tbilisi/"))
        self.assertTrue(any(l["url"].endswith("/ru/tbilisskie-bani/") for l in tbp["links"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
