"""Раздел /batumi/#botanical-garden ведёт на статью о саде (поручение d94, ТЗ batumi-botanical-garden-en, 30.11.2026).

После выкатки /batumi-botanical-garden/ короткий обзор сада в статье о Батуми отправляет читателя к полной статье.
Ссылка — внутри раздела #botanical-garden исходника и в собранной странице /batumi/; русская статья о Батуми
на английскую статью не ссылается (ссылки из русских статей — только на русские).
Запуск: python3 -m pytest -q tests/test_batumi_botanical_crosslink.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = "https://guide.100doc.ge/batumi-botanical-garden/"


def h3_section(md, sid):
    m = re.search(rf"^### [^\n]*\{{#{sid}\}}\n(.*?)(?=^##)", md, re.S | re.M)
    assert m, f"нет раздела #{sid}"
    return m.group(1)


def test_md_section_links_to_article():
    md = (ROOT / "content/en/batumi.md").read_text(encoding="utf-8")
    sec = h3_section(md, "botanical-garden")
    assert TARGET in sec, "в /batumi/#botanical-garden нет ссылки на /batumi-botanical-garden/"
    m = re.search(r"\[([^\]]+)\]\(" + re.escape(TARGET) + r"\)", sec)
    assert m and "Batumi Botanical Garden" in m.group(1), "анкор — название статьи с большой буквы"


def test_built_batumi_page_links_to_article():
    html = (ROOT / "batumi/index.html").read_text(encoding="utf-8")
    assert f'href="{TARGET}"' in html, "в собранной /batumi/ нет ссылки на статью о саде"


def test_article_exists():
    assert (ROOT / "batumi-botanical-garden/index.html").exists()
    sj = (ROOT / "build/site.json").read_text(encoding="utf-8")
    assert '"content/en/batumi-botanical-garden.md"' in sj


def test_ru_batumi_has_no_en_link():
    for p in (ROOT / "content/ru").glob("*.md"):
        assert TARGET not in p.read_text(encoding="utf-8"), f"{p.name}: русская статья ссылается на английскую"


# --- ru-часть (поручение d97, 30.11.2026): /ru/batumi/#botanicheskiy-sad ведёт на /ru/botanicheskij-sad-batumi/ ---
TARGET_RU = "https://guide.100doc.ge/ru/botanicheskij-sad-batumi/"


def test_ru_md_section_links_to_article():
    md = (ROOT / "content/ru/batumi.md").read_text(encoding="utf-8")
    sec = h3_section(md, "botanicheskiy-sad")
    m = re.search(r"\[([^\]]+)\]\(" + re.escape(TARGET_RU) + r"\)", sec)
    assert m, "в /ru/batumi/#botanicheskiy-sad нет ссылки на /ru/botanicheskij-sad-batumi/"
    assert "Ботанический сад Батуми" in m.group(1), "анкор — название статьи с большой буквы"


def test_ru_built_batumi_page_links_to_article():
    html = (ROOT / "ru/batumi/index.html").read_text(encoding="utf-8")
    assert f'href="{TARGET_RU}"' in html, "в собранной /ru/batumi/ нет ссылки на статью о саде"


def test_ru_article_exists():
    assert (ROOT / "ru/botanicheskij-sad-batumi/index.html").exists()
    sj = (ROOT / "build/site.json").read_text(encoding="utf-8")
    assert '"content/ru/botanicheskij-sad-batumi.md"' in sj


def test_en_batumi_has_no_ru_link():
    assert TARGET_RU not in (ROOT / "content/en/batumi.md").read_text(encoding="utf-8")
