"""Tờ ảnh gán mẫu C (mù): mỗi điểm 3 ô 400 m (S2 mùa mưa màu thật | mùa khô màu thật | mùa mưa NIR-SWIR-Red), ô 3x3 điểm ảnh ở giữa."""
import csv, sys, numpy as np, rasterio
from rasterio.windows import Window
from rasterio.warp import transform
from PIL import Image, ImageDraw
pts = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
S, Z, COLS, PER = 40, 3, 4, 32
with rasterio.open('/home/claude/data/stack/dienbien_features_2026_2mua.tif') as s:
    n = list(s.descriptions)
    sets = [([n.index(b) + 1 for b in ['B04_med', 'B03_med', 'B02_med']], 100, 1600),
            ([n.index(b) + 1 for b in ['B04_dry', 'B03_dry', 'B02_dry']], 100, 1800),
            ([n.index(b) + 1 for b in ['B08_med', 'B11_med', 'B04_med']], 300, 5000)]
    xs, ys = transform('EPSG:4326', s.crs, [float(p['lon']) for p in pts], [float(p['lat']) for p in pts])
    for sh in range(0, len(pts), PER):
        part = list(range(sh, min(sh + PER, len(pts))))
        rows = (len(part) + COLS - 1) // COLS
        cw = 3 * S * Z + 10
        out = Image.new('RGB', (COLS * cw, rows * (S * Z + 14)), 'white'); d0 = ImageDraw.Draw(out)
        for k, i in enumerate(part):
            r, c = s.index(xs[i], ys[i]); w = Window(c - S // 2, r - S // 2, S, S)
            x0, y0 = (k % COLS) * cw, (k // COLS) * (S * Z + 14)
            for j, (ii, lo, hi) in enumerate(sets):
                a = s.read(ii, window=w, boundless=True, fill_value=-32768).astype(float)
                a[a == -32768] = 0
                img = Image.fromarray(np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8).transpose(1, 2, 0)).resize((S * Z, S * Z), Image.NEAREST)
                dd = ImageDraw.Draw(img); q = (S // 2 - 1) * Z
                dd.rectangle([q, q, q + 3 * Z, q + 3 * Z], outline=(255, 0, 255), width=1)
                out.paste(img, (x0 + j * S * Z, y0 + 12))
            d0.text((x0 + 2, y0), pts[i]['id'], fill=(0, 0, 0))
        out.save(f'/tmp/c_{sh // PER:02d}.png')
print(len(pts))
