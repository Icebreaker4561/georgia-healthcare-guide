"""Поручение владельца d83 (01.12.2026): предел алкоголя за рулём в Грузии — по Кодексу об административных
правонарушениях, ст. 116 ч. 1 и примечание 10: опьянение = более 0,3 промилле этанола в крови водителя
(matsne.gov.ge/en/document/view/28216, сверено 25.11.2026). Фразы «цифры нет» / «no figure» больше не допускаются;
цифра — со сноской на Матсне; формулировку Канады «zero-tolerance» в английской статье о чаче оставить.

Запуск: python3 tests/test_drink_drive_limit.py
"""
import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
MATSNE = "https://matsne.gov.ge/en/document/view/28216"
PAGES = {
    "content/en/chacha-georgia.md": "chacha-georgia/index.html",
    "content/en/driving-in-georgia.md": "driving-in-georgia/index.html",
    "content/ru/chacha.md": "ru/chacha/index.html",
    "content/ru/za-rulem-v-gruzii.md": "ru/za-rulem-v-gruzii/index.html",
}
OLD = [
    r"(?i)no figure",
    r"(?i)give no figure for the limit",
    r"(?i)do not quote one",
    r"(?i)Цифру допустимого уровня мы",
    r"(?i)порог алкоголя и штрафы[^.]*\.[^.]*Цифры мы не приводим",
]
FIG = re.compile(r"0[.,]3\s*(промилле|per mille|‰)", re.I)


def sources(md):
    part = md.split("{#sources}", 1)[1]
    return re.findall(r"^- \[[^\]]*\]\(([^)]+)\)", part, re.M)


class DrinkDriveLimit(unittest.TestCase):
    def test_no_old_claim(self):
        for src in PAGES:
            md = (REPO / src).read_text(encoding="utf-8")
            for pat in OLD:
                self.assertNotRegex(md, pat, f"{src}: осталась старая фраза {pat}")

    def test_figure_with_footnote_to_matsne(self):
        for src in PAGES:
            md = (REPO / src).read_text(encoding="utf-8")
            body = md.split("{#sources}", 1)[0]
            paras = [p for p in body.split("\n\n") if FIG.search(p)]
            self.assertTrue(paras, f"{src}: нет абзаца с 0,3 промилле")
            srcs = sources(md)
            self.assertIn(MATSNE, srcs, f"{src}: в источниках нет Кодекса на matsne")
            n = srcs.index(MATSNE) + 1
            self.assertTrue(any(f"[^{n}]" in p for p in paras),
                            f"{src}: у цифры 0,3 нет сноски [^{n}] на Кодекс")
            self.assertTrue(any(re.search(r"116", p) for p in paras), f"{src}: не названа статья 116")

    def test_canada_zero_tolerance_kept(self):
        md = (REPO / "content/en/chacha-georgia.md").read_text(encoding="utf-8")
        self.assertIn("zero-tolerance policy for drinking and driving", md)

    def test_built(self):
        for src, html in PAGES.items():
            h = (REPO / html).read_text(encoding="utf-8")
            self.assertRegex(h, FIG, f"{html}: страница не пересобрана")


if __name__ == "__main__":
    unittest.main()
