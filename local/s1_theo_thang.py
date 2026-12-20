"""Kênh radar theo tháng cho cây công nghiệp (cao su rụng lá tháng 2), cùng lưới tệp chồng đặc trưng.

Ra GeoTIFF int16 (dB × 100, nodata -32768) ba kênh: VH_jan, VH_feb, dVH_feb_may (VH tháng 2 trừ tháng 5),
từ ảnh S1 RTC hướng lên quỹ đạo 26 của bộ Kaggle `kvnc-satellite-imagery-jan-may-2026` (tên tệp bắt đầu YYYYMMDD).
Dùng làm `--extra` cho `retrain.py`.

    python local/s1_theo_thang.py --stack D:/dienbien/dienbien_features_2026_2mua.tif ^
        --s1 D:/kvnc_janmay/s1_asc --out D:/dienbien/s1_vh_mua_kho.tif
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window, bounds, from_bounds

STRIP = 512


def mean_db(files: list, win_bounds, shape) -> np.ndarray:
    """Trung bình dB của VH (kênh 2, tuyến tính) qua các cảnh; NaN nơi không cảnh nào phủ."""
    acc, n = np.zeros(shape), np.zeros(shape)
    for s in files:
        a = s.read(2, window=from_bounds(*win_bounds, s.transform), boundless=True, fill_value=0, out_shape=shape)
        ok = a > 0
        acc[ok] += 10 * np.log10(a[ok])
        n[ok] += 1
    with np.errstate(invalid="ignore"):
        return np.where(n > 0, acc / np.maximum(n, 1), np.nan)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stack", type=Path, required=True)
    ap.add_argument("--s1", type=Path, required=True, help="thư mục ảnh S1 RTC (VV, VH tuyến tính)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    files = sorted(a.s1.glob("*.tif"))
    grp = {m: [rasterio.open(f) for f in files if f.name[4:6] == m] for m in ("01", "02", "05")}
    if not all(grp.values()):
        raise SystemExit(f"Cần ảnh tháng 1, 2 và 5 trong {a.s1}; có: {[f.name[:8] for f in files]}")
    with rasterio.open(a.stack) as s:
        prof, H, W, T = s.profile, s.height, s.width, s.transform
    prof.update(count=3, dtype="int16", nodata=-32768, compress="deflate", tiled=True, blockxsize=512,
                blockysize=512, BIGTIFF="YES")
    prof.pop("photometric", None)
    with rasterio.open(a.out, "w", **prof) as d:
        d.descriptions = ("VH_jan", "VH_feb", "dVH_feb_may")
        for r0 in range(0, H, STRIP):
            win = Window(0, r0, W, min(STRIP, H - r0))
            b, shape = bounds(win, T), (int(win.height), W)
            jan, feb, may = (mean_db(grp[m], b, shape) for m in ("01", "02", "05"))
            out = np.stack([jan, feb, feb - may]) * 100
            d.write(np.where(np.isnan(out), -32768, np.round(out)).astype("int16"), window=win)


if __name__ == "__main__":
    main()
