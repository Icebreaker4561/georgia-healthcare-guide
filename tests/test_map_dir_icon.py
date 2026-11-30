"""Значок «Маршрут» как в Google Картах — ромб со стрелкой поворота (владелец 30.11.2026:
нынешний самолётик читается как «моё местоположение»)."""
import pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build"))
import gmap  # noqa: E402

OLD = "M3 11l18-8-8 18-2-8z"
PAGES = [ROOT / "ru/karta/index.html", ROOT / "map/index.html"]


class DirIcon(unittest.TestCase):
    def test_no_location_arrow(self):
        self.assertNotIn(OLD, gmap.JS)
        for p in PAGES:
            self.assertNotIn(OLD, p.read_text(), p)

    def test_diamond_turn_icon_in_card_and_slides(self):
        self.assertIn('class="gm-dir"', gmap.JS, "значок в карточке, которую рисует скрипт")
        for p in PAGES:
            h = p.read_text()
            self.assertGreaterEqual(h.count('class="gm-dir"'), 30, f"{p}: значок у каждой карточки ленты")


if __name__ == "__main__":
    unittest.main()
