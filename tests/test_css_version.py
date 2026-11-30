"""Версия в ссылке на общий файл стилей (владелец 30.11.2026: «на проде не очень изменения видны»).

Без версии браузер держит старый assets/guide.css после выкатки. Ссылка несёт ?v= —
первые 10 знаков sha1 содержимого файла, у всех страниц одинаковая.
"""
import hashlib, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class CssVersion(unittest.TestCase):
    def test_every_page_links_current_version(self):
        v = hashlib.sha1((ROOT / "assets/guide.css").read_bytes()).hexdigest()[:10]
        pages = [p for p in ROOT.rglob("index.html") if ".git" not in p.parts and "node_modules" not in p.parts]
        self.assertGreater(len(pages), 50)
        bad = []
        for p in pages:
            h = p.read_text(encoding="utf-8")
            m = re.search(r'<link rel="stylesheet" href="[^"]*assets/guide\.css(\?v=([0-9a-f]+))?">', h)
            if not m:
                continue
            if m.group(2) != v:
                bad.append(f"{p.relative_to(ROOT)}: {m.group(1)}")
        self.assertEqual(bad, [], "\n".join(bad[:10]))


if __name__ == "__main__":
    unittest.main()
