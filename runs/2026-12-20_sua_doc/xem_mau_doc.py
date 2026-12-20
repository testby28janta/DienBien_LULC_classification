"""Rút ngẫu nhiên đối tượng khả nghi trên dốc lớn của bản đồ v4 và vẽ ảnh S2 để gán nhãn bằng mắt.

Khả nghi: nông nghiệp dốc trung bình > 30° (>= 0,5 ha), cây công nghiệp dốc > 25° (>= 0,3 ha).
Đợt 1 seed 20261220 (A = nông nghiệp, I = cây CN), đợt 2 seed 20261221 (B, J), loại đối tượng đã rút ở đợt 1.
Mỗi ô: S2 mùa khô RGB | S2 mùa mưa RGB | mùa khô NIR-SWIR-Red; viền hồng là đối tượng.

    python runs/2026-12-20_sua_doc/xem_mau_doc.py --v4 D:/dienbien/obia_7lop_v4 --seg D:/dienbien/obia_final/segments.tif \
        --stack D:/dienbien/dienbien_features_2026_2mua.tif --out runs/2026-12-20_sua_doc/anh_xem_mau
"""
import argparse
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.windows import Window

H = 40  # nửa cạnh ô, điểm ảnh 10 m


def rgb(a, lo, hi):
    return np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("--v4", "--seg", "--stack", "--out"):
        ap.add_argument(k, type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    d = np.load(a.v4 / "objects.npz", allow_pickle=True)
    fn, X, pred, xy = list(d["feat_names"]), d["X"], d["pred"], d["xy"]
    sd, area, el = X[:, fn.index("slope_mean")] / 100, X[:, fn.index("area_px")] * 0.01, X[:, fn.index("elev_mean")]
    c2 = np.where((pred == 2) & (sd > 30) & (area >= 0.5))[0]
    c3 = np.where((pred == 3) & (sd > 25) & (area >= 0.3))[0]
    r1 = np.random.default_rng(20261220)
    s2, s3 = r1.choice(c2, 40, replace=False), r1.choice(c3, 30, replace=False)
    r2 = np.random.default_rng(20261221)
    b2, b3 = r2.choice(np.setdiff1d(c2, s2), 40, replace=False), r2.choice(np.setdiff1d(c3, s3), 30, replace=False)
    np.savez(a.out / "doi_tuong.npz", A=s2, I=s3, B=b2, J=b3)
    st, sg = rasterio.open(a.stack), rasterio.open(a.seg)
    nm = list(st.descriptions)

    def chip(i):
        r, c = sg.index(*xy[i])
        w = Window(c - H, r - H, 2 * H, 2 * H)
        obj = sg.read(1, window=w, boundless=True, fill_value=0) == i + 1
        edge = obj & ~(np.roll(obj, 1, 0) & np.roll(obj, -1, 0) & np.roll(obj, 1, 1) & np.roll(obj, -1, 1))
        get = lambda b: st.read(nm.index(b) + 1, window=w, boundless=True, fill_value=-32768).astype(float)  # noqa: E731
        panes = [np.dstack([rgb(get(f"B04_{s}"), 0, 1500), rgb(get(f"B03_{s}"), 0, 1300), rgb(get(f"B02_{s}"), 0, 1200)])
                 for s in ("dry", "med")]
        panes.append(np.dstack([rgb(get("B08_dry"), 500, 4500), rgb(get("B11_dry"), 300, 3500), rgb(get("B04_dry"), 0, 1500)]))
        out = []
        for p in panes:
            p = p.copy()
            p[edge] = [255, 0, 255]
            out.append(np.pad(np.kron(p, np.ones((3, 3, 1), np.uint8)), ((0, 0), (0, 4), (0, 0)), constant_values=255))
        return np.hstack(out)

    for tag, ids in (("A", s2), ("I", s3), ("B", b2), ("J", b3)):
        for k in range((len(ids) + 9) // 10):
            tiles = []
            for j, i in enumerate(ids[k * 10:(k + 1) * 10]):
                im = Image.fromarray(np.pad(chip(i), ((20, 6), (0, 10), (0, 0)), constant_values=255))
                ImageDraw.Draw(im).text((3, 4), f"{tag}{k * 10 + j + 1:02d}  doc {sd[i]:.0f}  cao {el[i]:.0f} m  {area[i]:.1f} ha", fill="black")
                tiles.append(np.asarray(im))
            while len(tiles) % 2:
                tiles.append(np.full_like(tiles[0], 255))
            Image.fromarray(np.vstack([np.hstack(tiles[t:t + 2]) for t in range(0, len(tiles), 2)])).save(a.out / f"{tag}_{k}.jpg", quality=85)


if __name__ == "__main__":
    main()
