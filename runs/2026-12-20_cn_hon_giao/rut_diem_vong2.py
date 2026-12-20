"""Vòng 2 (có chủ đích, chỉ để lấy mẫu huấn luyện, không dùng ước lượng diện tích): điểm ở vùng hợp trồng cà phê,
mắc ca (cao 600-1300 m, dốc < 25°, cách khu dân cư/đô thị < 1,5 km) trên đất bản đồ v8 gọi là Rừng, Bụi hoặc Hỗn giao,
và 12 điểm ngẫu nhiên trong nhóm C (Rừng/Bụi phân vân) để biết thành phần nhóm này."""
import json, sys
import numpy as np, rasterio
from rasterio.enums import Resampling
from scipy import ndimage
from pyproj import Transformer

v8_tif, stack_tif, nhom_tif, out = sys.argv[1:5]
rng = np.random.default_rng(202612202)
to_ll = Transformer.from_crs(32648, 4326, always_xy=True)
F = 10   # 100 m
with rasterio.open(v8_tif) as m, rasterio.open(stack_tif) as st, rasterio.open(nhom_tif) as g:
    sh = (m.height // F, m.width // F)
    c = m.read(1, out_shape=sh, resampling=Resampling.mode)
    d = list(st.descriptions)
    el = st.read(d.index("elev") + 1, out_shape=sh, resampling=Resampling.average)
    sl = st.read(d.index("slope") + 1, out_shape=sh, resampling=Resampling.average) / 100
    grp = g.read(1, out_shape=sh, resampling=Resampling.mode)
    tr = m.transform * m.transform.scale(m.width / sh[1], m.height / sh[0])
dist = ndimage.distance_transform_edt(c != 1) * 100
zone = np.isin(c, [4, 5, 8]) & (el >= 600) & (el <= 1300) & (sl < 25) & (dist < 1500)
pts = []
for mask, n, tag in [(zone, 36, "Z"), (grp == 55, 12, "C")]:
    r, cc = np.nonzero(mask)
    for i in rng.choice(len(r), n, replace=False):
        x, y = tr * (cc[i] + 0.5, r[i] + 0.5)
        lon, lat = to_ll.transform(x, y)
        pts.append({"id": f"{tag}{len([p for p in pts if p['id'][0] == tag]) + 1:02d}", "nhom": tag, "lon": round(lon, 6), "lat": round(lat, 6), "v8": int(c[r[i], cc[i]])})
print(f"vùng chủ đích: {zone.sum() * 1:,} ha")
rng.shuffle(pts)
json.dump(pts, open(out, "w"), ensure_ascii=False, indent=0)
