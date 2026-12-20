"""Đặc trưng phát, đốt nương từ từng ngày ảnh S2 mùa khô 2026 (không lấy trung vị).

Nương được phát tháng 2-3, đốt tháng 3-4, gieo tháng 4-5; trung vị mùa khô trộn ảnh tháng 1 (chưa phát)
với tháng 4 (đã đốt) nên dấu hiệu bị loãng. Script lấy từng ngày (ghép các mảnh cùng ngày), rồi tính:
NDVI_min, BSI_max, NBR_min (giá trị cực trong mùa khô), NDVI_last, NBR_last (ngày muộn nhất có ảnh),
dNDVI, dNBR (cao nhất các ngày trước trừ ngày muộn nhất: sụt do phát, đốt), NDVI_amp (NDVI_med mùa
mưa trừ NDVI_min). Ra int16 x10000, nodata -32768, cùng lưới với stack.

    python local/mua_kho_theo_ngay.py --s2 D:/kvnc_janmay/s2 --stack D:/dienbien/dienbien_features_2026_2mua.tif \
        --out D:/dienbien/mua_kho_theo_ngay.tif
"""
import argparse
import logging
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from build_stack import S2_OFFSET, SCL_BAD, nd, read_on_grid

NAMES = ["NDVI_min", "BSI_max", "NBR_min", "NDVI_last", "NBR_last", "dNDVI", "dNBR", "NDVI_amp"]
BANDS = ["B02", "B04", "B08", "B11", "B12"]
NODATA = -32768
TILE = 1024
log = logging.getLogger(__name__)


def by_date(folder: Path) -> list[list[Path]]:
    """Nhóm tệp theo ngày chụp (8 ký tự đầu tên), sắp theo thời gian."""
    g = defaultdict(list)
    for f in sorted(folder.glob("*.tif")):
        g[f.name[:8]].append(f)
    return [g[d] for d in sorted(g)]


def date_indices(files: list[Path], tr, w, h, win) -> dict | None:
    """NDVI, BSI, NBR của một ngày; các mảnh chồng nhau lấy trung bình phần hợp lệ."""
    acc = []
    for f in files:
        a = read_on_grid(f, BANDS + ["SCL"], tr, w, h, win)
        if a is None:
            continue
        bad = np.isin(a[-1], SCL_BAD) | (a[:-1] <= 0).any(0)
        r = (a[:-1] + S2_OFFSET) / 10000.0
        r[:, bad] = np.nan
        acc.append(r)
    if not acc:
        return None
    with np.errstate(all="ignore"):
        b2, b4, b8, b11, b12 = np.nanmean(np.stack(acc), axis=0)
        return {"NDVI": nd(b8, b4), "BSI": nd(b11 + b4, b8 + b2), "NBR": nd(b8, b12)}


def features(days: list[dict], ndvi_wet: np.ndarray) -> dict:
    """Đặc trưng từ danh sách chỉ số theo ngày (cũ đến mới); NaN nơi không có ảnh."""
    s = {k: np.stack([d[k] for d in days]) for k in ("NDVI", "BSI", "NBR")}
    with np.errstate(all="ignore"):
        out = {"NDVI_min": np.nanmin(s["NDVI"], 0), "BSI_max": np.nanmax(s["BSI"], 0), "NBR_min": np.nanmin(s["NBR"], 0)}
        for k in ("NDVI", "NBR"):
            x = s[k]
            ok = np.isfinite(x)
            last_i = np.where(ok.any(0), x.shape[0] - 1 - np.argmax(ok[::-1], 0), 0)
            last = np.take_along_axis(x, last_i[None], 0)[0]
            t = np.arange(x.shape[0]).reshape((-1,) + (1,) * (x.ndim - 1))
            earlier = np.where(t < last_i[None], x, np.nan)
            out[f"{k}_last"] = last
            out[f"d{k}"] = np.nanmax(earlier, 0) - last      # NaN nếu chỉ có một ngày
        out["NDVI_amp"] = ndvi_wet - out["NDVI_min"]
    return out


def _work(args):
    groups, stack, r0, c0 = args
    with rasterio.open(stack) as st:
        tr, w, h = st.transform, st.width, st.height
        win = Window(c0, r0, min(TILE, w - c0), min(TILE, h - r0))
        nm = list(st.descriptions)
        wet = st.read(nm.index("NDVI_med") + 1, window=win).astype(np.float32)
    wet[wet == NODATA] = np.nan
    days = [d for d in (date_indices(g, tr, w, h, win) for g in groups) if d is not None]
    if not days:
        return r0, c0, None
    f = features(days, wet / 10000.0)
    return r0, c0, np.stack([np.where(np.isfinite(f[n]), np.clip(np.round(f[n] * 10000), -32767, 32767), NODATA)
                             for n in NAMES]).astype(np.int16)


def run(s2: Path, stack: Path, out: Path, processes: int = 2) -> None:
    groups = by_date(s2)
    log.info("Ngày ảnh: %s", [g[0].name[:8] for g in groups])
    with rasterio.open(stack) as st:
        prof = dict(driver="GTiff", width=st.width, height=st.height, count=len(NAMES), dtype="int16", crs=st.crs,
                    transform=st.transform, nodata=NODATA, compress="deflate", tiled=True, blockxsize=512,
                    blockysize=512, BIGTIFF="IF_SAFER")
        jobs = [(groups, stack, r, c) for r in range(0, st.height, TILE) for c in range(0, st.width, TILE)]
    with rasterio.open(out, "w", **prof) as dst, ProcessPoolExecutor(processes) as ex:
        dst.descriptions = tuple(NAMES)
        for r0, c0, blk in ex.map(_work, jobs):
            if blk is not None:
                dst.write(blk, window=Window(c0, r0, blk.shape[2], blk.shape[1]))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--s2", type=Path, required=True, help="thư mục S2 mùa khô (tên tệp bắt đầu bằng YYYYMMDD)")
    ap.add_argument("--stack", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--processes", type=int, default=2)
    a = ap.parse_args()
    run(a.s2, a.stack, a.out, a.processes)


if __name__ == "__main__":
    main()
