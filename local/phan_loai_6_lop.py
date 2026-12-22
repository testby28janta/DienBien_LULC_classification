"""Bản đồ 6 lớp Điện Biên 2026 từ đặc trưng của dac_trung_thoi_gian.py và mẫu H, H2.

1 HDB, 2 LDB, 3 FRS (rừng, cây bụi, đất bỏ hóa), 4 AGRL (đất canh tác 2026 và cây lâu năm), 5 WS, 6 OL.
Extra Trees 5 lớp (xây dựng gộp) theo đối tượng -> tinh chỉnh nước theo điểm ảnh -> bỏ mảnh dưới 0,1 ha
-> tách HDB khi mặt xây dựng (NDVI cao nhất < 0,40) chiếm từ 50 % ô 110 m.
Mô hình, bộ đặc trưng và ngưỡng chọn bằng CV khối 5 km trên mẫu H; không dùng tập kiểm tra D hay số liệu thống kê.

    python local/phan_loai_6_lop.py --dt D:/dienbien/dttg --mau data/samples --aoi ranh.geojson --out lulc6.tif
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import cv2
import numpy as np
import rasterio
from rasterio.features import sieve
from sklearn.ensemble import ExtraTreesClassifier

from build_stack import CRS, grid
from dac_trung_thoi_gian import TILE
from obia import image_context

BO = ("VV_01", "VH_01", "VV_02", "VH_02")            # S1 tháng 1-2 thiếu 9 % tỉnh; kênh late thiếu 61 %: bỏ để không lộ đường nối
CTX300 = ["NDVI_apr", "NDVI_wet", "B11_apr", "B04_wet", "VH_avg", "slope", "MNDWI_apr"]
CTX100 = ["NDVI_apr", "NDVI_wet", "B04_wet", "VH_avg"]
MAU = [(255, 255, 255), (178, 24, 43), (244, 165, 130), (27, 120, 55), (242, 226, 102), (33, 102, 172), (158, 158, 158)]
MIN_PX = 10


def load_objects(d: Path):
    off, tot, F, XY, NP, EL = {}, 0, [], [], [], []
    for f in sorted(d.glob("*.npz"), key=str):
        z = np.load(f)
        off[tuple(map(int, f.stem.split("_")))] = tot
        tot += len(z["n"])
        F.append(z["F"]), XY.append(z["xy"]), NP.append(z["n"]), EL.append(z["elong"])
    names = [str(n) for n in z["names"]]
    X = np.concatenate(F)
    F.clear()                                            # khoảng 0,5 GB, trả lại trước khi thêm cột ngữ cảnh
    XY, NP, EL = (np.concatenate(a) for a in (XY, NP, EL))
    ix = {k: j for j, k in enumerate(names)}

    def ctx(r, cols):
        V = X[:, [ix[c] for c in cols]].astype(np.float64)
        return image_context(XY, NP, np.where(np.isfinite(V), V, np.nanmedian(V, 0)), r)
    X = np.concatenate([X, ctx(300., CTX300), ctx(100., CTX100), EL[:, None].astype(np.float32),
                        np.log(NP)[:, None].astype(np.float32)], 1)
    names += [f"{c}_c300" for c in CTX300] + [f"{c}_c100" for c in CTX100] + ["elong", "logn"]
    return X, names, off


def read_samples(mau: Path, dt: Path, off: dict, tr) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chỉ số đối tượng, lớp, độ chắc: mẫu H tra theo tọa độ, mẫu H2 theo mã đối tượng."""
    o, y, c = [], [], []
    for r in csv.DictReader(open(mau / "mau_H_claude_gan_2026-12-22.csv", encoding="utf-8")):
        row, col = int((tr.f - float(r["y"])) // 10), int((float(r["x"]) - tr.c) // 10)
        k = (row // TILE * TILE, col // TILE * TILE)
        with rasterio.open(dt / f"{k[0]}_{k[1]}_seg.tif") as s:
            v = int(s.read(1, window=((row - k[0], row - k[0] + 1), (col - k[1], col - k[1] + 1)))[0, 0])
        assert v > 0, r["id"]
        o.append(off[k] + v - 1), y.append(int(r["lop"])), c.append(int(r["conf"]))
    for r in csv.DictReader(open(mau / "mau_H2_claude_gan_2026-12-22.csv", encoding="utf-8")):
        o.append(off[int(r["o_hang"]), int(r["o_cot"])] + int(r["doi_tuong"]) - 1), y.append(int(r["lop"])), c.append(int(r["conf"]))
    return np.array(o), np.array(y), np.array(c)


def ndvi_b11(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """NDVI và B11 từ ba kênh uint8 (B11, B08, B04) của tệp _rgb; NaN ở chỗ không có ảnh."""
    a = a.astype(np.float32)
    n, r = (a[1] - 1) / 254 * .45 + .05, (a[2] - 1) / 254 * .19 + .01
    q, b = (n - r) / (n + r), (a[0] - 1) / 254 * .35 + .03
    bad = (a <= 1).all(0)
    q[bad], b[bad] = np.nan, np.nan
    return q, b


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dt", type=Path, required=True)
    ap.add_argument("--mau", type=Path, required=True)
    ap.add_argument("--aoi", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    tr, w, h, _ = grid(a.aoi)
    X, names, off = load_objects(a.dt)
    o, y, conf = read_samples(a.mau, a.dt, off, tr)
    fs = [j for j, k in enumerate(names) if "late" not in k and k not in BO]
    m = ExtraTreesClassifier(600, min_samples_leaf=2, max_features=.4, n_jobs=-1, random_state=0)
    m.fit(X[o][:, fs], np.where(y == 1, 2, y), sample_weight=np.where(conf == 1, .5, 1.))
    P = np.concatenate([m.predict_proba(X[i:i + 100000][:, fs]).astype(np.float32) for i in range(0, len(X), 100000)])
    pr = m.classes_[P.argmax(1)].astype(np.uint8)
    P[:, list(m.classes_).index(5)] = -1
    alt = m.classes_[P.argmax(1)].astype(np.uint8)          # lớp thay thế cho bờ nằm trong đối tượng nước
    del X, P
    M, IM = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    for (r0, c0), k in off.items():
        s = rasterio.open(a.dt / f"{r0}_{c0}_seg.tif").read(1)
        rgb = rasterio.open(a.dt / f"{r0}_{c0}_rgb.tif").read([1, 2, 3, 4, 5, 6])
        (n1, b1), (n2, b2), ok = ndvi_b11(rgb[:3]), ndvi_b11(rgb[3:]), s > 0
        c, al = np.zeros(s.shape, np.uint8), np.zeros(s.shape, np.uint8)
        c[ok], al[ok] = pr[k + s[ok] - 1], alt[k + s[ok] - 1]
        N, B = np.where(np.isfinite(n2), n2, n1), np.where(np.isfinite(b2), b2, b1)
        land = (c == 5) & (N > .40) & (B > .10)
        c[land] = al[land]
        c[ok & (B < .075) & (N < .35)] = 5
        sl = np.s_[r0:r0 + s.shape[0], c0:c0 + s.shape[1]]
        M[sl], IM[sl] = np.where(ok, c, 0), (np.fmax(n1, n2) < .40) & ok
    inside = (M > 0).astype(np.uint8)
    M = sieve(M, MIN_PX, mask=inside, connectivity=8)
    share = cv2.blur(IM.astype(np.float32), (11, 11)) / np.maximum(cv2.blur(inside.astype(np.float32), (11, 11)), 1e-6)
    hdb = cv2.morphologyEx(((M == 2) & (share >= .5)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    M[hdb > 0] = 1
    M = sieve(M, MIN_PX, mask=(M > 0).astype(np.uint8), connectivity=8)
    with rasterio.open(a.out, "w", driver="GTiff", width=w, height=h, count=1, dtype="uint8", crs=CRS, transform=tr, nodata=0,
                       compress="deflate", tiled=True, blockxsize=512, blockysize=512) as d:
        d.write(M, 1)
        d.write_colormap(1, {i: (*MAU[i], 255) for i in range(1, 7)})
    print("sha256", hashlib.sha256(M.tobytes()).hexdigest()[:16], "ha", (np.bincount(M.ravel(), minlength=7)[1:] * .01).round(1).tolist())


if __name__ == "__main__":
    main()
