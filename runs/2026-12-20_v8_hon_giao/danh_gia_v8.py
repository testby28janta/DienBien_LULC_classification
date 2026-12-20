"""Đánh giá bản đồ v8 (8 lớp, lớp 8 = Hỗn giao): Stehman trên mẫu C2, và diện tích theo độ dốc, độ cao.

    python runs/2026-12-20_v8_hon_giao/danh_gia_v8.py MAU_C2.csv AREA_obia_final.csv MAP_v8.tif STACK.tif OUT_DIR
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from olofsson import Z95, stehman  # noqa: E402

NAMES = ["Đô thị", "Nông nghiệp", "Cây CN", "Rừng", "Cây bụi-cỏ", "Mặt nước", "Đất khác", "Hỗn giao"]
SLOPE = [0, 3, 8, 15, 25, 35, 91]
ELEV = [-1, 500, 800, 1200, 1600, 2000, 9000]

c2, strata_csv, map_tif, stack_tif, out = sys.argv[1:6]
out = Path(out)
d = pd.read_csv(c2)
old = pd.read_csv(strata_csv)
N = dict(zip(old["class"], old["area_ha"]))
x, y = Transformer.from_crs(4326, 32648, always_xy=True).transform(d.lon.values, d.lat.values)
with rasterio.open(map_tif) as r:
    d["new"] = [v[0] for v in r.sample(zip(x, y))]
tbl, oa, ci = stehman(d.map_class.to_numpy(), d.new.to_numpy(), d.ref_class.to_numpy(), N, list(range(1, 9)))

# OA riêng phần 7 lớp (bỏ Hỗn giao): ước lượng tỷ số theo tầng, như stehman()
h = d.map_class.to_numpy()
idx = [h == s for s in sorted(N)]
Nh = np.array([N[s] for s in sorted(N)], float)
tot = lambda v: sum(n * v[m].mean() for n, m in zip(Nh, idx))
yk = ((d.new == d.ref_class) & (d.new != 8)).to_numpy(float)
xk = (d.new != 8).to_numpy(float)
r7 = tot(yk) / tot(xk)
v7 = sum(n ** 2 * (np.var(yk[m], ddof=1) + r7 ** 2 * np.var(xk[m], ddof=1) - 2 * r7 * np.cov(yk[m], xk[m])[0, 1]) / m.sum()
         for n, m in zip(Nh, idx)) / tot(xk) ** 2
# trong Hỗn giao, mẫu C2 là lớp gì (diện tích ước lượng)
hg = {NAMES[k - 1]: round(tot(((d.new == 8) & (d.ref_class == k)).to_numpy(float))) for k in range(1, 8)}

txt = (tbl.round(3).to_string(index=False)
       + f"\nOA cả bản đồ (Hỗn giao tính là sai vì C2 không có lớp này) = {oa:.3f} ± {ci:.3f}, n = {len(d)}"
       + f"\nOA phần 7 lớp (bỏ Hỗn giao) = {r7:.3f} ± {Z95 * np.sqrt(v7):.3f}, n = {int(xk.sum())}"
       + f"\nMẫu C2 trong Hỗn giao: {int((d.new == 8).sum())} điểm; diện tích ước lượng theo nhãn C2 (ha): {hg}\n")
(out / "stehman_v8.txt").write_text(txt, encoding="utf-8")
print(txt)

# diện tích theo độ dốc, độ cao (theo điểm ảnh)
cnt_s = np.zeros((9, len(SLOPE) - 1))
cnt_e = np.zeros((9, len(ELEV) - 1))
with rasterio.open(map_tif) as m, rasterio.open(stack_tif) as st:
    desc = list(st.descriptions)
    px = abs(m.transform.a * m.transform.e) / 1e4
    for _, w in m.block_windows(1):
        c = m.read(1, window=w).ravel()
        sl, el = st.read([desc.index("slope") + 1, desc.index("elev") + 1], window=w).reshape(2, -1)
        ok = (c > 0) & (sl != st.nodata) & (el != st.nodata)
        si = np.digitize(sl[ok] / 100, SLOPE[1:-1])
        ei = np.digitize(el[ok], ELEV[1:-1])
        cnt_s += np.bincount(c[ok] * 6 + si, minlength=54).reshape(9, 6) * px
        cnt_e += np.bincount(c[ok] * 6 + ei, minlength=54).reshape(9, 6) * px
cols_s = ["0-3", "3-8", "8-15", "15-25", "25-35", ">35"]
cols_e = ["<500", "500-800", "800-1200", "1200-1600", "1600-2000", ">2000"]
pd.DataFrame(cnt_s[1:], index=NAMES, columns=cols_s).round(1).to_csv(out / "dien_tich_theo_do_doc.csv", encoding="utf-8-sig")
pd.DataFrame(cnt_e[1:], index=NAMES, columns=cols_e).round(1).to_csv(out / "dien_tich_theo_do_cao.csv", encoding="utf-8-sig")
print(pd.DataFrame(cnt_s[1:], index=NAMES, columns=cols_s).round(0))
