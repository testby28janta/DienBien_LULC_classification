"""Tờ ảnh duyệt mẫu: mỗi ứng viên một cặp ô 600 m (mùa mưa | mùa khô), đánh số theo thứ tự trong lớp."""
import json, sys, numpy as np, rasterio
from rasterio.windows import Window
from rasterio.warp import transform_geom
from shapely.geometry import shape
from PIL import Image, ImageDraw
src_geojson, cls, prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
fs = [f for f in json.load(open(src_geojson))['features'] if f['properties']['class'] == cls]
S, Z, PER, COLS = 60, 2, 30, 6
with rasterio.open('/home/claude/data/stack/dienbien_features_2026_2mua.tif') as s:
    n = list(s.descriptions)
    bw = [n.index(b) + 1 for b in ['B04_med', 'B03_med', 'B02_med']]
    bd = [n.index(b) + 1 for b in ['B04_dry', 'B03_dry', 'B02_dry']]
    for sh in range(0, len(fs), PER):
        part = fs[sh:sh + PER]
        rows = (len(part) + COLS - 1) // COLS
        out = Image.new('RGB', (COLS * (2 * S * Z + 8), rows * (S * Z + 16)), 'white')
        d0 = ImageDraw.Draw(out)
        for k, f in enumerate(part):
            g = shape(transform_geom('EPSG:4326', s.crs, f['geometry']))
            r, c = s.index(g.centroid.x, g.centroid.y)
            w = Window(c - S // 2, r - S // 2, S, S)
            x0, y0 = (k % COLS) * (2 * S * Z + 8), (k // COLS) * (S * Z + 16)
            for j, ii in enumerate((bw, bd)):
                a = s.read(ii, window=w, boundless=True, fill_value=0).astype(float)
                img = Image.fromarray(np.clip((a - 100) / 1600 * 255, 0, 255).astype(np.uint8).transpose(1, 2, 0)).resize((S * Z, S * Z), Image.NEAREST)
                dd = ImageDraw.Draw(img); inv = ~s.window_transform(w)
                pts = [tuple(np.array(inv * (px, py)) * Z) for px, py in g.exterior.coords]
                dd.line(pts + [pts[0]], fill=(255, 0, 255), width=2)
                out.paste(img, (x0 + j * S * Z, y0 + 14))
            d0.text((x0 + 2, y0), str(sh + k), fill=(0, 0, 0))
        out.save(f'{prefix}_{sh // PER:02d}.png')
print(len(fs))
