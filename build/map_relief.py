"""Рельеф Грузии для карты путеводителя: плитки высот Terrarium (AWS Open Data) -> отмывка рельефа
в проекции карты (равнопромежуточная, cos 42°), граница geoBoundaries. Выход: relief.webp + border.json."""
import json, math, sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
Z, X0, X1, Y0, Y1 = 9, 312, 323, 186, 193
# --- мозаика высот (меркатор)
rows = []
for y in range(Y0, Y1 + 1):
    row = []
    for x in range(X0, X1 + 1):
        a = np.asarray(Image.open(D / "tiles" / f"{x}_{y}.png").convert("RGB"), dtype=np.float64)
        row.append(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)
    rows.append(np.hstack(row))
H = np.vstack(rows)

# --- проекция карты (как в прототипе)
COS = math.cos(math.radians(42)); LON0, LAT0 = 39.75, 43.75; K = 1000 / ((47.0 - 39.75) * COS)
UX0, UX1, UY0, UY1, S = -60, 1060, -40, 600, 2.0   # область в единицах карты и пикселей на единицу
W, Hh = int((UX1 - UX0) * S), int((UY1 - UY0) * S)
ux = UX0 + (np.arange(W) + .5) / S; uy = UY0 + (np.arange(Hh) + .5) / S
lon = LON0 + ux / (COS * K); lat = LAT0 - uy / K
LON, LAT = np.meshgrid(lon, lat)
n = 2 ** Z
px = ((LON + 180) / 360 * n - X0) * 256
py = ((1 - np.log(np.tan(np.radians(LAT)) + 1 / np.cos(np.radians(LAT))) / math.pi) / 2 * n - Y0) * 256
def bilinear(img, x, y):
    x = np.clip(x - .5, 0, img.shape[1] - 1.001); y = np.clip(y - .5, 0, img.shape[0] - 1.001)
    x0 = x.astype(int); y0 = y.astype(int); fx = x - x0; fy = y - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
E = bilinear(H, px, py)

# --- отмывка: два источника света, мягко
cell = 1000 * (1 / K) * 111.32 / S          # метров в пикселе
gy, gx = np.gradient(E * 1.8, cell)
def shade(az, alt):
    az, alt = math.radians(az), math.radians(alt)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    return np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
sh = .65 * shade(315, 40) + .35 * shade(260, 55)
sh = np.clip((sh - sh.mean()) / (sh.std() * 2.6) + .5, 0, 1)

# --- цвет по высоте
stops = [(0, (226, 236, 214)), (250, (214, 229, 196)), (700, (204, 219, 182)), (1300, (222, 216, 186)),
         (2000, (226, 214, 196)), (2700, (234, 229, 222)), (3300, (246, 245, 243)), (4000, (255, 255, 255))]
def tint(e):
    xs = [s[0] for s in stops]; out = np.zeros(e.shape + (3,))
    for c in range(3): out[..., c] = np.interp(e, xs, [s[1][c] for s in stops])
    return out
land = tint(np.clip(E, 0, 5000))
mult = .70 + .46 * sh
land = np.clip(land * mult[..., None], 0, 255)
sea_mask = (E <= 0.5) & (LON < 42.2)
depth = np.clip(-E / 2000, 0, 1)
sea = np.stack([220 - 22 * depth, 236 - 16 * depth, 248 - 6 * depth], -1)
img = np.where(sea_mask[..., None], sea, land)

# --- граница Грузии: маска и контур в единицах карты
g = json.load(open(D / "georgia_adm0.geojson"))["features"][0]["geometry"]
polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
to_u = lambda p: ((p[0] - LON0) * COS * K, (LAT0 - p[1]) * K)
mask = Image.new("L", (W, Hh), 0); dr = ImageDraw.Draw(mask)
rings = []
for poly in polys:
    ring = [to_u(p) for p in poly[0]]; rings.append(ring)
    dr.polygon([((x - UX0) * S, (y - UY0) * S) for x, y in ring], fill=255)
m = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float64)[..., None] / 255
# за пределами Грузии: светлее и бледнее
grey = img.mean(-1, keepdims=True)
outside = (img * .35 + grey * .65) * .45 + 247 * .55
outside = np.where(sea_mask[..., None], img * .85 + 255 * .15, outside)
final = img * m + outside * (1 - m)
Image.fromarray(final.astype(np.uint8)).save(OUT / "relief.webp", quality=82, method=6)

def dp(pts, eps):  # упрощение Дугласа—Пекера
    if len(pts) < 3: return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]; L = math.hypot(x2 - x1, y2 - y1) or 1e-9
    d = [abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / L for x, y in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    return dp(pts[:i + 1], eps)[:-1] + dp(pts[i:], eps) if d[i - 1] > eps else [pts[0], pts[-1]]
sys.setrecursionlimit(10000)
ring_dp = lambda r: dp(r[:len(r)//2 + 1], .35)[:-1] + dp(r[len(r)//2:], .35)
json.dump([[[round(x, 1), round(y, 1)] for x, y in ring_dp(r)] for r in rings], open(OUT / "border.json", "w"))
print(W, Hh, round(E.min()), round(E.max()), (OUT / "relief.webp").stat().st_size, sum(len(r) for r in json.load(open(OUT / "border.json"))))
