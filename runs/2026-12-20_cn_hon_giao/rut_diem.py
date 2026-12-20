"""Rút điểm ngẫu nhiên phân tầng trong các nhóm Hỗn giao có dính cây CN (E=44, F=2, G=45) để gán nhãn bằng mắt."""
import json, sys
import numpy as np, rasterio
from pyproj import Transformer

nhom_tif, v7_tif, out, n_per = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
rng = np.random.default_rng(20261220)
to_ll = Transformer.from_crs(32648, 4326, always_xy=True)
TEN = {44: "E", 2: "F", 45: "G"}
pts = []
with rasterio.open(nhom_tif) as g, rasterio.open(v7_tif) as m:
    a = g.read(1)
    for code, ten in TEN.items():
        r, c = np.nonzero(a == code)
        for i in rng.choice(len(r), n_per, replace=False):
            x, y = g.xy(r[i], c[i])
            lon, lat = to_ll.transform(x, y)
            v7 = int(next(m.sample([(x, y)]))[0])
            pts.append({"id": f"{ten}{len([p for p in pts if p['nhom'] == ten]) + 1:02d}", "nhom": ten, "lon": round(lon, 6), "lat": round(lat, 6), "v7": v7})
rng.shuffle(pts)   # trộn thứ tự để khi xem không biết nhóm
json.dump(pts, open(out, "w"), ensure_ascii=False, indent=0)
print(len(pts))
