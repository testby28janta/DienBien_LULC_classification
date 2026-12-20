"""Tờ ảnh S2 2026 cho các điểm duyệt: mỗi điểm 3 ô 600 m (tháng 9-11 màu thật | mùa khô màu thật | NIR-SWIR-đỏ tháng 9-11), đánh số theo thứ tự trong diem.json."""
import json, sys
import numpy as np, rasterio
from rasterio.windows import Window
from pyproj import Transformer
from PIL import Image, ImageDraw

pts, stack, prefix = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
S, Z, PER, COLS = 60, 3, 12, 2
tr = Transformer.from_crs(4326, 32648, always_xy=True)
with rasterio.open(stack) as s:
    n = list(s.descriptions)
    sets = [([n.index(b) + 1 for b in bs], lo, hi) for bs, lo, hi in
            [(["B04_med", "B03_med", "B02_med"], 100, 1500), (["B04_dry", "B03_dry", "B02_dry"], 100, 1700),
             (["B08_med", "B11_med", "B04_med"], 100, 4000)]]
    for sh in range(0, len(pts), PER):
        part = pts[sh:sh + PER]
        W = 3 * S * Z + 12
        out = Image.new("RGB", (COLS * W, ((len(part) + COLS - 1) // COLS) * (S * Z + 18)), "white")
        d0 = ImageDraw.Draw(out)
        for k, p in enumerate(part):
            x, y = tr.transform(p["lon"], p["lat"])
            r, c = s.index(x, y)
            win = Window(c - S // 2, r - S // 2, S, S)
            x0, y0 = (k % COLS) * W, (k // COLS) * (S * Z + 18)
            for j, (ii, lo, hi) in enumerate(sets):
                a = s.read(ii, window=win, boundless=True, fill_value=0).astype(float)
                img = Image.fromarray(np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8).transpose(1, 2, 0)).resize((S * Z, S * Z), Image.NEAREST)
                dd = ImageDraw.Draw(img); cc = S * Z // 2; rr = 3 * Z
                dd.ellipse([cc - rr, cc - rr, cc + rr, cc + rr], outline=(255, 0, 255), width=2)
                out.paste(img, (x0 + j * (S * Z + 4), y0 + 16))
            d0.text((x0 + 2, y0 + 2), f"#{sh + k}", fill=(0, 0, 0))
        out.save(f"{prefix}_{sh // PER}.png")
