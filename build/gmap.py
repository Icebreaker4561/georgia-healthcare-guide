"""Карта достопримечательностей: /map/ (en) и /ru/karta/ (ru). Владелец 29.11.2026: «Окей, давай выкатывай».

Точки собираются из шапок статей при каждой сборке — карта обновляется сама (tests/test_map.py):
  geo: широта, долгота · map_cat: city|mount|sea|nature|hist · map_note: фраза для карточки · map_name: подпись;
  статья с geo без map_cat ложится на точку с тем же geo; map: no — у статьи с region точки нет.
Подложка — своя: рельеф assets/img/map/relief.webp (build/map_relief.py: высоты Terrain Tiles, AWS Open Data;
граница geoBoundaries, CC BY-SA 2.0) в той же проекции, что и метки (равнопромежуточная, cos 42°).
"""
import html
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "build" / "site.json").read_text(encoding="utf-8"))
BASE = SITE["base"]
COS = math.cos(math.radians(42))
LON0, LAT0 = 39.75, 43.75
K = 1000 / ((47.0 - 39.75) * COS)
REL = {"en": "map/", "ru": "ru/karta/"}
LABEL = {"en": "Map", "ru": "Карта"}
SRC = {"en": "content/en/map.md", "ru": "content/ru/karta.md"}
CATS = ["city", "mount", "sea", "nature", "hist"]
# крупные места подписаны на карте сразу (на компьютере), остальные — при приближении
MAJOR = {"tbilisi", "batumi", "kutaisi", "mtskheta", "borjomi", "sighnaghi", "kazbegi", "svaneti", "vardzia",
         "david-gareja", "ureki", "tusheti"}
UI = {
    "ru": {"eyebrow": "Интерактивная карта", "all": "Все места", "more": "Подробнее", "more_full": "Подробнее о месте",
           "route": "Маршрут", "route_aria": "Маршрут до места", "zin": "Приблизить", "zout": "Отдалить", "prev": "Предыдущие места", "next": "Следующие места",
           "cats": {"city": "Города", "mount": "Горы", "sea": "Море", "nature": "Природа", "hist": "История"},
           "geo": [["Чёрное море", 40.35, 42.1, 1], ["Россия", 44.6, 43.45, 0], ["Турция", 42.6, 41.05, 0],
                   ["Армения", 44.3, 40.95, 0], ["Азербайджан", 46.5, 41.15, 0]],
           "filter": "Что показать", "places": "Места на карте", "map_aria": "Карта Грузии с достопримечательностями",
           "credit": "Рельеф: Terrain Tiles (AWS Open Data). Граница: geoBoundaries, CC BY-SA 2.0. Фото и рисунки — путеводитель."},
    "en": {"eyebrow": "Interactive map", "all": "All places", "more": "Read more", "more_full": "Read more",
           "route": "Directions", "route_aria": "Directions to the place", "zin": "Zoom in", "zout": "Zoom out", "prev": "Previous places", "next": "Next places",
           "cats": {"city": "Cities", "mount": "Mountains", "sea": "Sea", "nature": "Nature", "hist": "History"},
           "geo": [["Black Sea", 40.35, 42.1, 1], ["Russia", 44.6, 43.45, 0], ["Turkey", 42.6, 41.05, 0],
                   ["Armenia", 44.3, 40.95, 0], ["Azerbaijan", 46.5, 41.15, 0]],
           "filter": "Show", "places": "Places on the map", "map_aria": "Map of Georgia with its landmarks",
           "credit": "Relief: Terrain Tiles (AWS Open Data). Border: geoBoundaries, CC BY-SA 2.0. Photos and illustrations: the guide."},
}
COLOR = {"city": "#2b52e8", "mount": "#6d28d9", "sea": "#0e7490", "nature": "#15803d", "hist": "#c2410c"}
ICON = {
    "city": '<path d="M5 20V10l5-3v13M10 20V5l7 3v12M17 20v-8l3 1.5V20M3 20h18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
    "mount": '<path d="M2.5 19.5l7-12 4 6.5 2.5-3.5 5.5 9z" fill="currentColor"/>',
    "sea": '<path d="M3 9.5c2 0 2-1.6 4.5-1.6S9.5 9.5 12 9.5s2-1.6 4.5-1.6 2.5 1.6 4.5 1.6M3 15c2 0 2-1.6 4.5-1.6S9.5 15 12 15s2-1.6 4.5-1.6S19 15 21 15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "nature": '<path d="M12 3l5.5 7.5h-3l4 6H5.5l4-6h-3z" fill="currentColor"/><rect x="11" y="16" width="2" height="5" rx="1" fill="currentColor"/>',
    "hist": '<path d="M4 21V9h2.5V6h2v3h2V6h3v3h2V6h2v3H20v12h-5.5v-4.5a2.5 2.5 0 0 0-5 0V21z" fill="currentColor"/>',
}


def esc(s):
    return html.escape(str(s), quote=True)


def to_xy(lat, lon):
    return (lon - LON0) * COS * K, (LAT0 - lat) * K


def _front(p):
    if "_front" in p:
        return p["_front"]
    m = re.match(r"---\n(.*?)\n---\n", (ROOT / p["src"]).read_text(encoding="utf-8"), re.S)
    return {k.strip(): v.strip().strip('"') for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)}


def _url(p):
    return BASE + ("" if p["lang"] == "en" else "ru/") + p["slug"] + "/"


def _photo(p, f):
    key = p.get("key") or p["slug"]
    if f.get("map_img") and (ROOT / "assets" / "img" / key / f["map_img"]).exists():
        return f"assets/img/{key}/{f['map_img']}"  # своя квадратная картинка для карты, если og — схема
    og = f.get("og")
    if not og:
        return ""
    stem, ext = og.rsplit(".", 1)
    for name in (f"{stem}-mob.{ext}", og):
        if (ROOT / "assets" / "img" / key / name).exists():
            return f"assets/img/{key}/{name}"
    return ""


def pins(lang, extra=None):
    """Точки карты на языке lang из шапок статей (+ extra — для проверки автообновления)."""
    pages = [p for p in SITE["pages"] if p["lang"] == lang and p["slug"] and p.get("layout") != "map"] + list(extra or [])
    by_geo, out = {}, []
    for p in pages:
        f = _front(p)
        if not f.get("geo") or not f.get("map_cat"):
            continue
        lat, lon = (float(x) for x in f["geo"].split(","))
        x, y = to_xy(lat, lon)
        pin = {"name": f.get("map_name") or f.get("nav") or f.get("crumb") or p["slug"], "cat": f["map_cat"],
               "note": f.get("map_note", ""), "lat": lat, "lon": lon, "x": round(x, 1), "y": round(y, 1),
               "img": _photo(p, f), "major": 1 if p.get("pair") in MAJOR else 0,
               "links": [{"url": _url(p), "title": f.get("nav") or f.get("crumb") or p["slug"]}]}
        by_geo[(round(lat, 4), round(lon, 4))] = pin
        out.append(pin)
    for p in pages:
        f = _front(p)
        if f.get("geo") and not f.get("map_cat"):
            lat, lon = (float(x) for x in f["geo"].split(","))
            pin = by_geo.get((round(lat, 4), round(lon, 4)))
            if pin is None:
                raise ValueError(f"{p.get('src', p['slug'])}: geo без map_cat и без точки с тем же geo")
            pin["links"].append({"url": _url(p), "title": f.get("nav") or f.get("crumb") or p["slug"]})
    out.sort(key=lambda q: (-q["major"], q["name"]))
    for i, q in enumerate(out):
        q["id"] = i
    return out


def ld(lang, page_url, name):
    items = [{"@type": "ListItem", "position": i + 1, "item": {
        "@type": "TouristAttraction", "name": q["name"], "description": q["note"], "url": q["links"][0]["url"],
        "geo": {"@type": "GeoCoordinates", "latitude": q["lat"], "longitude": q["lon"]}}} for i, q in enumerate(pins(lang))]
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "url": page_url, "inLanguage": lang,
            "numberOfItems": len(items), "itemListElement": items}


def _route(q):
    return f"https://www.google.com/maps/dir/?api=1&destination={q['lat']},{q['lon']}"


def _tag(lang, c):
    return (f'<span class="gm-tag" style="color:{COLOR[c]};background:color-mix(in srgb,{COLOR[c]} 10%,#fff)">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICON[c]}</svg>{esc(UI[lang]["cats"][c])}</span>')


def _also(q):
    li = "".join(f'<li><a href="{esc(l["url"])}">{esc(l["title"])}</a></li>' for l in q["links"][1:])
    return f'<ul class="gm-also">{li}</ul>' if li else ""


def _card(lang, q, pre):
    u = UI[lang]
    extra = _also(q)
    return (f'<img class="gm-ph" src="{pre}{q["img"]}" alt="{esc(q["name"])}" width="720" height="720" decoding="async">'
            f'<div class="gm-in">{_tag(lang, q["cat"])}<h2>{esc(q["name"])}</h2><p>{esc(q["note"])}</p>{extra}'
            f'<div class="gm-btns"><a class="gm-btn" href="{esc(q["links"][0]["url"])}">{u["more_full"]}<span aria-hidden="true">→</span></a>'
            f'<a class="gm-btn2" href="{esc(_route(q))}" target="_blank" rel="noopener">{_ROUTE_SVG}{u["route"]}</a></div></div>')


_ROUTE_SVG = ('<svg class="gm-dir" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.6l10.4 10.4L12 22.4 1.6 12z" fill="currentColor"/><path d="M8.6 15.5v-3.2a1.6 1.6 0 0 1 1.6-1.6h5.2M13 8.2l2.6 2.5-2.6 2.5" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>')  # как в Google Картах: ромб со стрелкой поворота


def main_html(lang, pre, meta, crumbs):
    u = UI[lang]
    ps = pins(lang)
    first = next(q for q in ps if q["links"][0]["url"].rstrip("/").endswith(("kazbegi",)))
    chips = f'<button type="button" aria-pressed="true" data-cat="">{u["all"]}</button>' + "".join(
        f'<button type="button" aria-pressed="false" data-cat="{c}"><svg viewBox="0 0 24 24" style="color:{COLOR[c]}" '
        f'aria-hidden="true">{ICON[c]}</svg>{esc(u["cats"][c])}</button>' for c in CATS)
    items = "".join(
        f'<li><a class="gm-item" data-id="{q["id"]}" href="{esc(q["links"][0]["url"])}"><img src="{pre}{q["img"]}" alt="" '
        f'width="44" height="44" loading="lazy" decoding="async"><span>{esc(q["name"])}<small style="color:{COLOR[q["cat"]]}">'
        f'{esc(u["cats"][q["cat"]])}</small></span></a></li>' for q in ps)
    slides = "".join(
        f'<div class="gm-slide" data-id="{q["id"]}"><img class="gm-ph" src="{pre}{q["img"]}" alt="{esc(q["name"])}" width="640" '
        f'height="360" loading="lazy" decoding="async"><div class="gm-in">{_tag(lang, q["cat"])}<b>{esc(q["name"])}</b>'
        f'<p>{esc(q["note"])}</p>{_also(q)}<div class="gm-btns"><a class="gm-more" href="{esc(q["links"][0]["url"])}">{u["more"]} →</a>'
        f'<a class="gm-btn2" href="{esc(_route(q))}" target="_blank" rel="noopener" aria-label="{u["route_aria"]}">{_ROUTE_SVG}</a>'
        f'</div></div></div>' for q in ps)
    border = json.loads((ROOT / "build" / "map-border.json").read_text(encoding="utf-8"))
    bpath = "".join("M" + "L".join(f"{x},{y}" for x, y in r) + "Z" for r in border)
    data = {"pins": ps, "border": bpath, "relief": f"{pre}assets/img/map/relief.webp",
            "geo": [[t, *to_xy(la, lo), s] for t, lo, la, s in u["geo"]], "icons": ICON, "colors": COLOR,
            "cats": u["cats"], "ui": {k: u[k] for k in ("more", "more_full", "route", "route_aria")}, "first": first["id"]}
    data_json = json.dumps(ps, ensure_ascii=False).replace("</", "<\\/")
    cfg_json = json.dumps({k: v for k, v in data.items() if k != "pins"}, ensure_ascii=False).replace("</", "<\\/")
    return (f'<div class="gm">{crumbs}<p class="gm-eyebrow">{u["eyebrow"]}</p><h1>{esc(meta["h1"])}</h1>'
            f'<p class="gm-lead">{esc(meta["lead"])}</p>'
            f'<div class="gm-chips" id="gm-chips" role="group" aria-label="{u["filter"]}">{chips}</div>'
            f'<div class="gm-layout"><div class="gm-col"><div class="gm-box" id="gm-box">'
            f'<svg id="gm-map" viewBox="0 0 1000 560" role="img" aria-label="{u["map_aria"]}">'
            f'<image href="{pre}assets/img/map/relief.webp" x="-60" y="-40" width="1120" height="640" preserveAspectRatio="none"/></svg>'
            f'<div class="gm-zoom"><button type="button" id="gm-zin" aria-label="{u["zin"]}">+</button>'
            f'<button type="button" id="gm-zout" aria-label="{u["zout"]}">−</button></div></div>'
            f'<div class="gm-railw"><button type="button" class="gm-arr gm-l" id="gm-prev" aria-label="{u["prev"]}">'
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg></button>'
            f'<div class="gm-rail" id="gm-rail" aria-label="{u["places"]}">{slides}</div>'
            f'<button type="button" class="gm-arr gm-r" id="gm-next" aria-label="{u["next"]}">'
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button></div>'
            f'<p class="gm-credit">{u["credit"]}</p></div>'
            f'<aside class="gm-side"><div class="gm-card" id="gm-card" aria-live="polite">{_card(lang, first, pre)}</div>'
            f'<ul class="gm-list" id="gm-list" aria-label="{u["places"]}">{items}</ul></aside></div></div>'
            f'<script type="application/json" id="gm-data">{data_json}</script>'
            f'<script type="application/json" id="gm-cfg">{cfg_json}</script>')


CSS = """
.mbar .mlink{display:flex;align-items:center;min-height:44px;padding:0 4px;font-size:14.5px;font-weight:700;color:var(--text-2);border-bottom:1px solid var(--border);text-decoration:none}
.mbar .mlink:hover,.mbar .mlink[aria-current]{color:var(--primary);text-decoration:none}
.mbar .mlink:focus-visible{outline:2px solid var(--primary);outline-offset:-2px}
@media (min-width:900px){.mbar .mlink{padding:0 12px;border:0;border-radius:10px;font-size:14px}.mbar .mlink:hover{background:var(--soft)}.mbar .mlink[aria-current]{background:var(--c-action-soft)}}
.gm{max-width:1320px;margin:0 auto;padding:20px 0 40px}
.gm h1{font-size:clamp(21px,6.4vw,34px);line-height:1.15;margin:0 0 8px;font-weight:800;letter-spacing:-.01em;hyphens:auto;overflow-wrap:break-word}
.gm-eyebrow{font-size:11.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);margin:12px 0 6px}
.gm-lead{color:var(--text-2);margin:0 0 18px;max-width:640px;font-size:16px}
.gm-chips{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 6px;margin:0 -2px 12px;scrollbar-width:none;-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 28px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 28px),transparent)}
.gm-chips::-webkit-scrollbar{display:none}
.gm-chips button{flex:none;min-height:44px;padding:0 16px 0 12px;border-radius:999px;border:1px solid var(--border);background:#fff;font:600 14px var(--font-ui);color:var(--text-2);display:flex;align-items:center;gap:8px;cursor:pointer;transition:background .15s,border-color .15s}
.gm-chips button:hover{background:var(--soft)}
.gm-chips button svg{width:22px;height:22px;flex:none}
.gm-chips button[aria-pressed=true]{background:var(--c-chip-bg);border-color:#c7d0ff;color:var(--ink)}
.gm-chips button:focus-visible,.gm-zoom button:focus-visible,.gm-item:focus-visible,.gm-slide:focus-visible,.gm-pin:focus-visible,.gm-btn:focus-visible,.gm-btn2:focus-visible,.gm-more:focus-visible{outline:2px solid var(--primary);outline-offset:2px}
.gm-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}
.gm-col{min-width:0}
.gm-box{position:relative;width:100%;border-radius:20px;overflow:hidden;background:#eef0ee;touch-action:none;aspect-ratio:1000/560;max-height:calc(100vh - 32px);max-height:calc(100dvh - 32px);box-shadow:0 1px 0 var(--border),0 12px 32px -18px rgba(28,52,201,.35)}
.gm-box svg{display:block;width:100%;height:100%;cursor:grab;user-select:none;-webkit-user-select:none}
.gm-box svg.gm-drag{cursor:grabbing}
.gm-zoom{position:absolute;right:12px;top:12px;display:flex;flex-direction:column;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(16,24,32,.12)}
.gm-zoom button{width:44px;height:44px;border:0;border-bottom:1px solid var(--border);background:#fff;font:600 22px var(--font-ui);color:var(--text);cursor:pointer}
.gm-zoom button:last-child{border-bottom:0}
.gm-zoom button:hover{background:var(--soft)}
.gm-pin{cursor:pointer}
.gm-pin .gm-hit{fill:transparent}
.gm-pin .gm-body{transition:transform .15s ease-out}
.gm-pin:hover .gm-body,.gm-pin.gm-sel .gm-body{transform:scale(1.2)}
.gm-pin.gm-dim{opacity:.15;pointer-events:none}
.gm-lbl{font-family:var(--font-ui);font-weight:700;fill:var(--text);paint-order:stroke;stroke:rgba(255,255,255,.92);stroke-linejoin:round;pointer-events:none}
.gm-geo{font-family:var(--font-ui);font-weight:700;fill:#7d8799;letter-spacing:.14em;text-transform:uppercase;pointer-events:none;paint-order:stroke;stroke:rgba(255,255,255,.7);stroke-width:3px}
.gm-geo.gm-seaname{fill:#7ea3c4;font-style:italic;letter-spacing:.3em}
.gm-credit{margin:8px 2px 0;font-size:11.5px;color:var(--muted)}
.gm-card{flex:none;border-radius:20px;background:#fff;overflow:hidden;box-shadow:0 1px 0 var(--border),0 12px 32px -20px rgba(16,24,32,.4);border:1px solid var(--border)}
.gm-card .gm-ph{display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;background:#eef0f5}
.gm-in{padding:16px}
.gm-tag{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;padding:4px 10px 4px 6px;border-radius:999px}
.gm-tag svg{width:16px;height:16px}
.gm-card h2{font-size:22px;margin:10px 0 4px;line-height:1.2}
.gm-card p{margin:0 0 14px;color:var(--text-2);font-size:14.5px}
.gm-also{list-style:none;margin:-6px 0 14px;padding:0;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;font-weight:600}
.gm-also a{display:inline-flex;min-height:32px;align-items:center}
.gm-btns{display:grid;grid-template-columns:1fr auto;gap:8px}
.gm-btn{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border-radius:12px;background:var(--primary);color:#fff;text-decoration:none;font-weight:700;font-size:15px;transition:background .15s}
.gm-btn:hover{background:var(--c-action-press);color:#fff;text-decoration:none}
.gm-btn2{display:flex;align-items:center;justify-content:center;gap:6px;min-height:48px;min-width:48px;padding:0 14px;border-radius:12px;border:1px solid var(--border);color:var(--text);text-decoration:none;font-weight:700;font-size:14px;background:#fff}
.gm-btn2:hover{background:var(--soft);text-decoration:none}
.gm-btn2 svg{width:18px;height:18px}
.gm-btn2 .gm-dir{width:20px;height:20px;color:var(--primary)}
.gm-list{position:relative;list-style:none;margin:0;border:1px solid var(--border);border-radius:20px;padding:8px;overflow:auto;min-height:160px}
.gm-item{display:flex;align-items:center;gap:12px;min-height:56px;padding:6px 8px;border-radius:12px;font-weight:600;font-size:14.5px;color:var(--text);text-decoration:none}
.gm-item:hover,.gm-item.gm-on{background:var(--c-action-soft);text-decoration:none}
.gm-item img{width:44px;height:44px;border-radius:10px;object-fit:cover;flex:none;background:#eef0f5}
.gm-item small{display:block;font-weight:600;font-size:12px}
.gm-railw{position:relative}
.gm-arr{display:none}
.gm-rail{display:flex;align-items:flex-start;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;margin:4px -20px 0;padding:4px 20px 12px;scrollbar-width:none;position:relative}
.gm-rail::-webkit-scrollbar{display:none}
.gm-slide{flex:0 0 min(78%,320px);scroll-snap-align:center;border-radius:18px;border:1px solid var(--border);background:#fff;overflow:hidden;color:inherit;cursor:pointer;transition:box-shadow .15s,border-color .15s}
.gm-slide:hover{border-color:#c7d0ff}
.gm-slide.gm-on{border-color:var(--primary);box-shadow:0 0 0 1px var(--primary) inset}
.gm-slide .gm-ph{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;background:#eef0f5}
.gm-slide .gm-in{padding:12px 14px 14px}
.gm-slide b{display:block;font-size:17px;margin:6px 0 2px}
.gm-slide p{margin:0 0 10px;font-size:13.5px;color:var(--text-2);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.gm-more{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:10px;background:var(--c-action-soft);color:var(--primary);font-weight:700;font-size:14px;text-decoration:none}
.gm-slide .gm-btn2{min-height:44px}
@media (max-width:999px){
  .gm-side{display:none}
}
@media (max-width:767px){
  .gm-lead{font-size:15px}
  .gm-box{aspect-ratio:4/3.2;border-radius:16px}
  .gm-zoom{top:auto;bottom:10px;right:10px;flex-direction:row}
  .gm-zoom button{border-bottom:0;border-right:1px solid var(--border)}
  .gm-zoom button:last-child{border-right:0}
}
@media (min-width:1000px){
  .page.map{max-width:1480px}
  .gm{max-width:none;padding:24px 24px 48px}
  .gm-layout{grid-template-columns:minmax(0,1fr) 300px;gap:20px;align-items:stretch}
  .gm-col{container-type:inline-size}
  .gm-box{aspect-ratio:auto;height:clamp(460px,calc(100dvh - 210px),720px);max-height:64cqw}
  .gm-side{display:flex;flex-direction:column;gap:12px;contain:size;min-height:0}
  .gm-card h2{margin-top:6px}
  .gm-list{display:none}
  .gm-card{position:sticky;top:16px}
  .gm-rail{display:flex;margin:12px 0 0;padding:2px 2px 8px;scroll-snap-type:x proximity;scroll-padding:0 2px}
  .gm-slide{flex:0 0 206px;scroll-snap-align:start;border-radius:16px}
  .gm-slide .gm-ph{aspect-ratio:16/9}
  .gm-slide .gm-in{padding:10px 12px 12px}
  .gm-slide b{font-size:15.5px;margin:4px 0 2px}
  .gm-slide p{font-size:13px;margin-bottom:8px}
  .gm-slide .gm-tag{font-size:11.5px}
  .gm-slide .gm-more,.gm-slide .gm-btn2{min-height:40px;font-size:13.5px}
  .gm-arr{display:flex;align-items:center;justify-content:center;position:absolute;top:calc(50% - 26px);z-index:2;width:44px;height:44px;border-radius:50%;border:1px solid var(--border);background:#fff;color:var(--text);cursor:pointer;box-shadow:0 4px 14px -4px rgba(16,24,32,.25);transition:opacity .15s,background .15s}
  .gm-arr:hover{background:var(--soft)}
  .gm-arr:focus-visible{outline:2px solid var(--primary);outline-offset:2px}
  .gm-arr[disabled]{opacity:0;pointer-events:none}
  .gm-arr svg{width:20px;height:20px}
  .gm-arr.gm-l{left:-14px}
  .gm-arr.gm-r{right:-14px}
}
@media (min-width:1000px) and (max-width:1199px){.gm-card .gm-btns{grid-template-columns:1fr}}
@media (min-width:1200px){.gm{padding:24px 32px 48px}.gm-layout{grid-template-columns:minmax(0,1fr) 360px}}
@media (min-width:1400px){.gm-layout{grid-template-columns:minmax(0,1fr) 400px}}
@media (min-width:1000px) and (max-height:820px){.gm-card p{margin-bottom:10px}}
@media (prefers-reduced-motion:reduce){.gm-pin .gm-body,.gm-slide,.gm-chips button,.gm-btn{transition:none}}
"""

JS = r"""(function(){
var D=JSON.parse(document.getElementById('gm-data').textContent),C=JSON.parse(document.getElementById('gm-cfg').textContent);
var P=D,NS='http://www.w3.org/2000/svg',svg=document.getElementById('gm-map');
function el(t,a,p){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);return e}
var vb={x:0,y:0,w:1000,h:560},filter='',sel=null,mob=null,moved=false;
var base=el('g',{}),pinsG=el('g',{}),labelsG=el('g',{});
base.appendChild(svg.querySelector('image'));
el('path',{d:C.border,fill:'none',stroke:'#fff','stroke-width':3.2,'stroke-linejoin':'round',opacity:.9},base);
el('path',{d:C.border,fill:'none',stroke:'#7d8aa3','stroke-width':1.1,'stroke-linejoin':'round','stroke-dasharray':'5 3'},base);
var defs=el('defs',{});defs.innerHTML='<filter id="gm-sh" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-opacity=".28"/></filter>';
C.geo.forEach(function(g){var t=el('text',{x:g[1],y:g[2],'class':'gm-geo'+(g[3]?' gm-seaname':''),'text-anchor':'middle'},base);t.textContent=g[0]});
var PIN='M0 0C-3-5.5-12-10-12-19a12 12 0 1 1 24 0c0 9-9 13.5-12 19z';
P.forEach(function(p){
  var g=el('g',{'class':'gm-pin',tabindex:0,role:'button','aria-label':p.name},pinsG);p.g=g;
  var b=el('g',{'class':'gm-body'},g);
  el('circle',{'class':'gm-hit',cx:0,cy:-16,r:31},b);
  el('path',{d:PIN,fill:C.colors[p.cat],stroke:'#fff','stroke-width':2,filter:'url(#gm-sh)'},b);
  var ic=el('svg',{x:-8,y:-27,width:16,height:16,viewBox:'0 0 24 24',color:'#fff'},b);ic.innerHTML=C.icons[p.cat];
  p.lbl=el('text',{'class':'gm-lbl'},labelsG);p.lbl.textContent=p.name;
  g.addEventListener('click',function(){if(!moved)select(p,true)});
  g.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();select(p,true)}});
});
function render(){
  svg.setAttribute('viewBox',vb.x+' '+vb.y+' '+vb.w+' '+vb.h);
  var s=svg.getBoundingClientRect().width/vb.w,zoom=1000/vb.w,k=(mob?0.72:1)/s;
  P.forEach(function(p){
    p.g.setAttribute('transform','translate('+p.x+','+p.y+') scale('+k+')');
    var show=(p.major&&!mob)||zoom>=(mob?2.4:1.7)||p===sel,off=filter&&p.cat!==filter;
    p.lbl.style.display=show?'':'none';p.lbl.style.opacity=off?0:1;
    p.lbl.setAttribute('font-size',(13/s).toFixed(2));p.lbl.setAttribute('stroke-width',(3.5/s).toFixed(2));
    p.lbl.setAttribute('x',p.x+15*k);p.lbl.setAttribute('y',p.y-13*k);
    p.g.classList.toggle('gm-dim',!!off);p.g.classList.toggle('gm-sel',p===sel);
  });
  if(sel)pinsG.appendChild(sel.g);
  svg.querySelectorAll('.gm-geo').forEach(function(t){t.setAttribute('font-size',(12/s).toFixed(2))});
}
var RM=matchMedia('(prefers-reduced-motion: reduce)');
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function tag(c){var col=C.colors[c];return '<span class="gm-tag" style="color:'+col+';background:color-mix(in srgb,'+col+' 10%,#fff)"><svg viewBox="0 0 24 24" aria-hidden="true">'+C.icons[c]+'</svg>'+esc(C.cats[c])+'</span>'}
var RSVG='<svg class="gm-dir" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.6l10.4 10.4L12 22.4 1.6 12z" fill="currentColor"/><path d="M8.6 15.5v-3.2a1.6 1.6 0 0 1 1.6-1.6h5.2M13 8.2l2.6 2.5-2.6 2.5" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function route(p){return 'https://www.google.com/maps/dir/?api=1&amp;destination='+p.lat+','+p.lon}
var imgBase=C.relief.replace('assets/img/map/relief.webp','');
function select(p,fromMap,instant){
  sel=p;render();
  var also=p.links.slice(1).map(function(l){return '<li><a href="'+esc(l.url)+'">'+esc(l.title)+'</a></li>'}).join('');
  document.getElementById('gm-card').innerHTML='<img class="gm-ph" src="'+imgBase+p.img+'" alt="'+esc(p.name)+'" width="720" height="720" decoding="async"><div class="gm-in">'+tag(p.cat)+'<h2>'+esc(p.name)+'</h2><p>'+esc(p.note)+'</p>'+(also?'<ul class="gm-also">'+also+'</ul>':'')+'<div class="gm-btns"><a class="gm-btn" href="'+esc(p.links[0].url)+'">'+esc(C.ui.more_full)+'<span aria-hidden="true">→</span></a><a class="gm-btn2" href="'+route(p)+'" target="_blank" rel="noopener">'+RSVG+esc(C.ui.route)+'</a></div></div>';
  document.querySelectorAll('.gm-item,.gm-slide').forEach(function(i){i.classList.toggle('gm-on',+i.dataset.id===p.id)});
  if(fromMap){
    var beh=instant||RM.matches?'auto':'smooth';
    var sl=document.querySelector('.gm-slide[data-id="'+p.id+'"]');
    if(sl&&sl.offsetParent){var R=sl.parentNode;R.scrollTo({left:Math.max(0,sl.offsetLeft-(R.clientWidth-sl.clientWidth)/2),behavior:beh})}
    var it=document.querySelector('.gm-item[data-id="'+p.id+'"]');
    if(it&&it.offsetParent){var L=document.getElementById('gm-list');L.scrollTo({top:it.parentNode.offsetTop-L.clientHeight/2+it.offsetHeight/2,behavior:beh})}
  }
}
var rail=document.getElementById('gm-rail'),prev=document.getElementById('gm-prev'),next=document.getElementById('gm-next');
function arrows(){prev.disabled=rail.scrollLeft<4;next.disabled=rail.scrollLeft+rail.clientWidth>rail.scrollWidth-4}
function page(d){rail.scrollBy({left:d*Math.max(240,rail.clientWidth*0.8),behavior:RM.matches?'auto':'smooth'})}
prev.addEventListener('click',function(){page(-1)});next.addEventListener('click',function(){page(1)});
rail.addEventListener('scroll',arrows,{passive:true});addEventListener('resize',arrows);
var chips=document.getElementById('gm-chips');
chips.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){
  filter=b.dataset.cat;chips.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});
  document.querySelectorAll('.gm-item').forEach(function(i){i.parentNode.hidden=!!filter&&P[+i.dataset.id].cat!==filter});
  document.querySelectorAll('.gm-slide').forEach(function(i){i.hidden=!!filter&&P[+i.dataset.id].cat!==filter});
  render();rail.scrollLeft=0;arrows();
})});
document.querySelectorAll('.gm-item').forEach(function(it){var p=P[+it.dataset.id];
  it.addEventListener('mouseenter',function(){p.g.classList.add('gm-sel')});
  it.addEventListener('mouseleave',function(){if(p!==sel)p.g.classList.remove('gm-sel')});
  it.addEventListener('click',function(e){if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();select(p);centerOn(p)});
});
document.querySelectorAll('.gm-slide').forEach(function(sl){var p=P[+sl.dataset.id];sl.tabIndex=0;
  sl.addEventListener('click',function(e){if(e.target.closest('a'))return;select(p);centerOn(p)});
  sl.addEventListener('keydown',function(e){if(e.target===sl&&(e.key==='Enter'||e.key===' ')){e.preventDefault();select(p);centerOn(p)}});
});
function ratio(){var r=svg.getBoundingClientRect();return r.height/r.width||0.56}
function clamp(){vb.x=Math.min(Math.max(vb.x,-60),1060-vb.w);var top=-40,bot=600;vb.y=vb.h>=bot-top?(top+bot-vb.h)/2:Math.min(Math.max(vb.y,top),bot-vb.h)}
function zoomAt(f,cx,cy){if(cx==null){cx=vb.x+vb.w/2;cy=vb.y+vb.h/2}var w=Math.min(1000,Math.max(140,vb.w/f)),h=w*ratio();vb.x=cx-(cx-vb.x)*(w/vb.w);vb.y=cy-(cy-vb.y)*(h/vb.h);vb.w=w;vb.h=h;clamp();render()}
function centerOn(p){if(vb.w>520)vb.w=480;vb.h=vb.w*ratio();vb.x=p.x-vb.w/2;vb.y=p.y-vb.h/2;clamp();render()}
function fit(){mob=innerWidth<768;vb=mob?{x:205,w:760}:{x:0,w:1000};vb.h=vb.w*ratio();vb.y=(mob?265:290)-vb.h/2;clamp();render()}
document.getElementById('gm-zin').onclick=function(){zoomAt(1.6)};
document.getElementById('gm-zout').onclick=function(){zoomAt(1/1.6)};
svg.addEventListener('wheel',function(e){e.preventDefault();var r=svg.getBoundingClientRect();zoomAt(e.deltaY<0?1.2:1/1.2,vb.x+(e.clientX-r.left)/r.width*vb.w,vb.y+(e.clientY-r.top)/r.height*vb.h)},{passive:false});
var ptrs=new Map(),last=null,pinch=null;
svg.addEventListener('pointerdown',function(e){ptrs.set(e.pointerId,e);last={x:e.clientX,y:e.clientY};moved=false});
svg.addEventListener('pointermove',function(e){
  if(!ptrs.has(e.pointerId))return;ptrs.set(e.pointerId,e);var r=svg.getBoundingClientRect();
  if(ptrs.size===2){var v=Array.from(ptrs.values()),d=Math.hypot(v[0].clientX-v[1].clientX,v[0].clientY-v[1].clientY);if(pinch)zoomAt(d/pinch);pinch=d;moved=true;return}
  var dx=e.clientX-last.x,dy=e.clientY-last.y;if(!moved&&Math.abs(dx)+Math.abs(dy)<5)return;
  if(!moved){moved=true;svg.classList.add('gm-drag');try{svg.setPointerCapture(e.pointerId)}catch(_){}}
  vb.x-=dx/r.width*vb.w;vb.y-=dy/r.height*vb.h;last={x:e.clientX,y:e.clientY};clamp();render()});
function up(e){ptrs.delete(e.pointerId);pinch=null;if(!ptrs.size){svg.classList.remove('gm-drag');setTimeout(function(){moved=false},0)}else{var o=Array.from(ptrs.values())[0];last={x:o.clientX,y:o.clientY}}}
svg.addEventListener('pointerup',up);svg.addEventListener('pointercancel',up);
addEventListener('resize',function(){if(mob!==(innerWidth<768))return fit();vb.h=vb.w*ratio();clamp();render()});
fit();select(P[C.first],true,true);arrows();
})();"""



def page(lang):
    """Страница карты для сборщика (в site.json её нет — сборщик добавляет при сборке)."""
    return {"slug": REL[lang].rstrip("/").split("/")[-1], "lang": lang, "src": SRC[lang], "pair": "map",
            "key": "map", "section": "places", "layout": "map"}
