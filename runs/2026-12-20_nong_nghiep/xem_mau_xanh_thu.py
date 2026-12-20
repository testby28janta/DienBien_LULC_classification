"""Rút 40 đối tượng nông nghiệp của bản thử A (thư mục obia_7lop_v7 khi chạy) có dấu phát, đốt mùa khô nhưng tháng 9-11 xanh lại, vẽ ảnh từng ngày.

Khả nghi: nông nghiệp, NDVI_med >= 0,78, diện tích >= 0,5 ha, NBR_min < 0,15 hoặc NDVI_min < 0,45; seed 20261222.
Mỗi ô: S2 12/1 | 26/3 | 12/4/2026 (màu thật, xám là không có ảnh) | trung vị tháng 9-11/2026; viền hồng là đối tượng.

    python runs/2026-12-20_nong_nghiep/xem_mau_xanh_thu.py --v7 D:/dienbien/thu_A --seg D:/dienbien/obia_final/segments.tif \
        --stack D:/dienbien/dienbien_features_2026_2mua.tif --s2 D:/kvnc_janmay/s2 --out runs/2026-12-20_nong_nghiep/anh_xem_mau
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.windows import Window

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "local"))
from build_stack import S2_OFFSET, SCL_BAD, read_on_grid  # noqa: E402

H = 40
DAYS = ("20260112", "20260326", "20260412")


def rgb(a, lo, hi):
    return np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("--v7", "--seg", "--stack", "--s2", "--out"):
        ap.add_argument(k, type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    d = np.load(a.v7 / "objects.npz", allow_pickle=True)
    fn, X, p, xy = list(d["feat_names"]), d["X"], d["pred"], d["xy"]
    g = lambda n: X[:, fn.index(n)]  # noqa: E731
    ar, nmed, nbr, nmin, sd = g("area_px") * 0.01, g("NDVI_med_mean") / 1e4, g("NBR_min_mean") / 1e4, g("NDVI_min_mean") / 1e4, g("slope_mean") / 100
    cand = np.where((p == 2) & (nmed >= 0.78) & (ar >= 0.5) & ((nbr < 0.15) | (nmin < 0.45)))[0]
    s = np.random.default_rng(20261222).choice(cand, 40, replace=False)
    np.save(a.out / "doi_tuong_G.npy", s)
    st, sg = rasterio.open(a.stack), rasterio.open(a.seg)
    nm, tr, W, Hh = list(st.descriptions), st.transform, st.width, st.height
    days = {k: sorted(a.s2.glob(k + "*.tif")) for k in DAYS}

    def day_rgb(files, win):
        acc = []
        for f in files:
            x = read_on_grid(f, ["B04", "B03", "B02", "SCL"], tr, W, Hh, win)
            if x is None:
                continue
            r = x[:3] + S2_OFFSET
            r[:, np.isin(x[3], SCL_BAD) | (x[:3] <= 0).any(0)] = np.nan
            acc.append(r)
        if not acc:
            return np.full((2 * H, 2 * H, 3), 200, np.uint8)
        with np.errstate(all="ignore"):
            m = np.nanmean(np.stack(acc), 0)
        out = np.dstack([rgb(m[0], 0, 1500), rgb(m[1], 0, 1300), rgb(m[2], 0, 1200)])
        out[np.isnan(m[0])] = 200
        return out

    def chip(i):
        r, c = sg.index(*xy[i])
        w = Window(c - H, r - H, 2 * H, 2 * H)
        obj = sg.read(1, window=w, boundless=True, fill_value=0) == i + 1
        edge = obj & ~(np.roll(obj, 1, 0) & np.roll(obj, -1, 0) & np.roll(obj, 1, 1) & np.roll(obj, -1, 1))
        get = lambda b: st.read(nm.index(b) + 1, window=w, boundless=True, fill_value=-32768).astype(float)  # noqa: E731
        panes = [day_rgb(days[k], w) for k in DAYS]
        panes.append(np.dstack([rgb(get("B04_med"), 0, 1500), rgb(get("B03_med"), 0, 1300), rgb(get("B02_med"), 0, 1200)]))
        out = []
        for q in panes:
            q = q.copy()
            q[edge] = [255, 0, 255]
            out.append(np.pad(np.kron(q, np.ones((3, 3, 1), np.uint8)), ((0, 0), (0, 4), (0, 0)), constant_values=255))
        return np.hstack(out)

    for k in range(4):
        tiles = []
        for j, i in enumerate(s[k * 10:(k + 1) * 10]):
            im = Image.fromarray(np.pad(chip(i), ((20, 6), (0, 10), (0, 0)), constant_values=255))
            ImageDraw.Draw(im).text((3, 4), f"G{k * 10 + j + 1:02d}  NDVI 9-11 {nmed[i]:.2f}  NBRmin {nbr[i]:.2f}  doc {sd[i]:.0f}  {ar[i]:.1f} ha", fill="black")
            tiles.append(np.asarray(im))
        Image.fromarray(np.vstack([np.hstack(tiles[t:t + 2]) for t in range(0, 10, 2)])).save(a.out / f"G_{k}.jpg", quality=85)


if __name__ == "__main__":
    main()
