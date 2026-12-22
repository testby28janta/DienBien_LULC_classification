"""Phân đoạn và đặc trưng đa thời gian 2026 theo đối tượng (~0,5 ha), cho bản đồ 6 lớp.

Mỗi ô 1536 điểm ảnh (đọc dư PAD điểm mỗi phía để nới mặt nạ mây không đứt ở mép):
1. S2 từng ngày: SCL + phép thử HOT (B02 - 0,5·B04) tìm mây sót + bóng tối sót; mở hình thái rồi mới nới,
   để mái nhà sáng (đốm nhỏ) không bị coi là mây.
2. Tổ hợp: Apr (12/4), dry_min/max (12/1, 26/3, 12/4), wet (trung bình 22/9, 12/10), late (28/11, thiếu thì để trống).
3. S1 hướng lên: VV, VH trung bình từng tháng (1, 2, 5..12), tính trên giá trị tuyến tính rồi đổi dB.
4. SLIC trên kênh nhiều thời điểm, rồi trung bình (và độ lệch chuẩn vài kênh) theo đối tượng.

Ra <out>/<hàng>_<cột>.npz (F, xy, n), _seg.tif (nhãn trong ô), _rgb.tif (B11,B08,B04 của Apr, wet, late để xem).
Chạy lại thì bỏ qua ô đã xong.

    python local/dac_trung_thoi_gian.py --s2 A/s2 B/s2 --s1 A/s1_asc B/s1_asc --dem dem.tif --aoi ranh.geojson --out dt --workers 2
"""
from __future__ import annotations

import argparse
import logging
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window

from build_stack import CRS, dem_block, grid, nd, read_on_grid
from obia import object_stats, segment, shape_stats

log = logging.getLogger("dttg")
TILE, PAD, OBJ_PX = 1536, 48, 50
S2B = ["B02", "B03", "B04", "B05", "B08", "B11", "B12"]
HOT_CLOUD = 0.06
DRY, WET, LATE = ("20260112", "20260326", "20260412"), ("20260922", "20261012"), "20261128"
APR = "20260412"
MONTHS = ["01", "02", "05", "06", "07", "08", "09", "10", "11", "12"]
IDX = ["NDVI", "NBR", "BSI", "NDRE", "MNDWI"]
STD_OF = ["NDVI_apr", "NDVI_wet", "B04_wet", "B08_wet", "B11_apr", "slope", "VH_avg"]


def by_date(folders: list[Path]) -> dict[str, list[Path]]:
    g = defaultdict(list)
    for d in folders:
        for f in sorted(d.glob("*.tif")):
            g[re.search(r"2026\d{4}", f.name).group(0)].append(f)
    return dict(g)


def cloud_mask(r: dict, scl: np.ndarray, ref: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(mặt nạ chặt, mặt nạ nhẹ): True là bỏ. Nhẹ chỉ gồm vùng mây/bóng đã mở hình thái, chưa nới.

    ref: ngày 12/4 (không mây) để bắt mây vụn: sáng hơn hẳn ref ở B02, còn mái nhà sáng ở cả hai ngày.
    """
    none = np.isin(scl, (0, 1)) | (r["B04"] <= -0.09)
    k = np.ones((5, 5), np.uint8)
    cl = np.isin(scl, (3, 8, 9, 10)) | (r["B02"] - 0.5 * r["B04"] > HOT_CLOUD)
    # bóng sót: tối ở NIR và SWIR nhưng vẫn còn NDVI (nước và ruộng ngập có NDVI thấp nên không dính)
    cl |= (r["B08"] < 0.12) & (r["B11"] < 0.06) & (nd(r["B08"], r["B04"]) > 0.35)
    core = cv2.morphologyEx(cl.astype(np.uint8), cv2.MORPH_OPEN, k)
    big = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))   # nới 80 m
    if ref is not None:
        vun = (r["B02"] - 0.5 * r["B04"] > 0.045) & (r["B02"] - ref["B02"] > 0.04)
        # bóng vụn chỉ xét trong 400 m quanh mây, để không xóa sườn khuất nắng tháng 11
        near = cv2.dilate((vun | (core > 0)).astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
        vun |= near & (r["B08"] < 0.6 * ref["B08"]) & (r["B11"] < 0.6 * ref["B11"]) & (nd(r["B08"], r["B04"]) > 0.35)
        vun = cv2.medianBlur(vun.astype(np.uint8), 3)
        core |= vun
        big |= cv2.dilate(vun, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    return none | (big > 0), none | (core > 0)


def read_day(files: list[Path], tr, w, h, win, ref=None) -> tuple[dict, np.ndarray, np.ndarray] | None:
    """Phản xạ một ngày (các mảnh ghép theo thứ tự, mảnh sau lấp chỗ trống) và hai mặt nạ."""
    acc = scl = None
    for f in files:
        a = read_on_grid(f, S2B + ["SCL"], tr, w, h, win)
        if a is None:
            continue
        if acc is None:
            acc, scl = a[:-1], a[-1]
        else:
            fill = scl == 0
            acc[:, fill], scl[fill] = a[:-1][:, fill], a[-1][fill]
    if acc is None or not (scl > 0).any():
        return None
    r = dict(zip(S2B, (acc - 1000.0) / 10000.0))
    hard, soft = cloud_mask(r, scl, ref)
    return r, hard, soft


def composite(days: list, band: str, level: int) -> np.ndarray | None:
    x = [np.where(d[level], np.nan, d[0][band]) for d in days]
    return np.nanmean(np.stack(x), 0) if x else None


def indices(b: dict) -> dict:
    return {"NDVI": nd(b["B08"], b["B04"]), "NBR": nd(b["B08"], b["B12"]), "NDRE": nd(b["B08"], b["B05"]),
            "MNDWI": nd(b["B03"], b["B11"]), "BSI": nd(b["B11"] + b["B04"], b["B08"] + b["B02"])}


def make_layers(s2: dict, s1: dict, dem: Path, tr, w, h, win) -> dict:
    """Mọi lớp đặc trưng mức điểm ảnh trên cửa sổ win (đã gồm phần dư)."""
    shape, nan = (win.height, win.width), lambda: np.full((win.height, win.width), np.nan, np.float32)
    day, ref = {}, None
    for k in sorted(s2, key=lambda k: k != APR):            # ngày 12/4 trước, làm chuẩn cho các ngày mùa mưa
        v = read_day(s2[k], tr, w, h, win, ref if k > APR else None)
        if v is not None:
            day[k] = v
            ref = v[0] if k == APR else ref
    L = {}

    def comp(keys):
        ds = [day[k] for k in keys if k in day]
        if not ds:
            return {b: nan() for b in S2B}
        out = {}
        for b in S2B:
            x = composite(ds, b, 1)
            gap = np.isnan(x)
            if gap.any():
                x[gap] = composite(ds, b, 2)[gap]        # chỗ không ngày nào sạch: lùi về mặt nạ nhẹ
            out[b] = x.astype(np.float32)
        return out
    for tag, keys in (("apr", [APR]), ("wet", WET), ("late", [LATE])):
        b = comp(keys)
        L.update({f"{k}_{tag}": v for k, v in b.items()})
        L.update({f"{k}_{tag}": v for k, v in indices(b).items()})
    per = [indices({b: np.where(day[k][1], np.nan, day[k][0][b]) for b in S2B}) for k in DRY if k in day]
    for i in ("NDVI", "NBR", "BSI", "MNDWI"):
        s = np.stack([p[i] for p in per] or [nan()])
        L[f"{i}_drymin"], L[f"{i}_drymax"] = np.nanmin(s, 0), np.nanmax(s, 0)
    allv = np.stack([L["NDVI_drymin"], L["NDVI_drymax"], L["NDVI_wet"], L["NDVI_late"]])
    L["NDVI_min"], L["NDVI_max"] = np.nanmin(allv, 0), np.nanmax(allv, 0)
    L["dNDVI_wet_late"] = L["NDVI_wet"] - L["NDVI_late"]
    L["dNDVI_wet_apr"] = L["NDVI_wet"] - L["NDVI_apr"]

    vh = []
    for m in MONTHS:
        acc, n = np.zeros((2, *shape), np.float32), np.zeros(shape, np.float32)
        for d, ff in s1.items():
            if d[4:6] != m:
                continue
            for f in ff:
                a = read_on_grid(f, ["vv", "vh"], tr, w, h, win)
                if a is not None:
                    ok = (a > 0).all(0)
                    acc[:, ok] += a[:, ok]
                    n[ok] += 1
        x = np.where(n > 0, 10 * np.log10(np.maximum(acc, 1e-6) / np.maximum(n, 1)), np.nan).astype(np.float32)
        L[f"VV_{m}"], L[f"VH_{m}"] = x
        vh.append(x[1])
    wetvh = np.stack(vh[2:])                                # tháng 5..12, phủ kín cả tỉnh
    L["VH_avg"], L["VH_amp"] = np.nanmean(wetvh, 0), np.nanmax(wetvh, 0) - np.nanmin(wetvh, 0)
    L["VH_harvest"] = np.nanmax(wetvh[2:5], 0) - np.nanmin(wetvh[5:8], 0)   # đỉnh T7-9 trừ đáy T10-12: thu hoạch
    L.update({k: v.astype(np.float32) for k, v in dem_block(dem, tr, w, h, win).items()})
    return L


def work(a: tuple) -> str:
    s2, s1, dem, aoi, out, r0, c0 = a
    np.seterr(all="ignore")
    import warnings
    warnings.simplefilter("ignore", RuntimeWarning)
    tr, w, h, geoms = grid(aoi)
    win = Window(c0, r0, min(TILE, w - c0), min(TILE, h - r0))
    stem = out / f"{r0}_{c0}"
    if stem.with_suffix(".npz").exists():
        return "bỏ qua"
    ttr = rasterio.windows.transform(win, tr)
    inside = ~geometry_mask(geoms, (win.height, win.width), ttr)
    # dời gốc lưới ra ngoài PAD điểm để cửa sổ có phần dư luôn nằm trong lưới
    ptr = tr @ rasterio.Affine.translation(-PAD, -PAD)
    pwin = Window(c0, r0, win.width + 2 * PAD, win.height + 2 * PAD)
    L = make_layers(s2, s1, dem, ptr, w + 2 * PAD, h + 2 * PAD, pwin)
    L = {k: v[PAD:-PAD, PAD:-PAD] for k, v in L.items()}

    def u(x, lo, hi):                                       # chuẩn hóa chung cho mọi ô; chỗ trống lấy trung vị ô
        x = np.where(np.isfinite(x), x, np.nanmedian(x[inside]) if np.isfinite(x[inside]).any() else (lo + hi) / 2)
        return np.clip((x - lo) / (hi - lo), 0, 1).astype(np.float32)
    seg_img = np.stack([u(L["NDVI_apr"], .1, .9), u(L["NDVI_wet"], .2, .95), u(L["B11_apr"], .08, .4), u(L["B04_wet"], .01, .15),
                        u(L["B08_wet"], .1, .5), u(L["B11_wet"], .05, .35), u(cv2.blur(L["VH_avg"], (3, 3)), -20, -10)])
    lbl = segment(seg_img, inside, OBJ_PX, 0.1)
    n = int(lbl.max())
    names = [k for k in L if not (k[:3] in ("B03", "B12") and k.endswith("late"))]
    lf, cnt_all = lbl.ravel(), np.bincount(lbl.ravel(), minlength=n + 1)[1:]
    F = np.empty((n, len(names) + len(STD_OF)), np.float32)
    for j, k in enumerate(names):
        x = L[k].ravel()
        ok = np.isfinite(x)
        c = np.bincount(lf[ok], minlength=n + 1)[1:]
        F[:, j] = np.where(c >= 0.3 * cnt_all, np.bincount(lf[ok], x[ok].astype(np.float64), n + 1)[1:] / np.maximum(c, 1), np.nan)
    for j, k in enumerate(STD_OF):
        x = L[k]
        F[:, len(names) + j] = object_stats(lbl, np.where(np.isfinite(x), x, np.nanmean(x))[None], n)[1:, 1]
    s = shape_stats(lbl, n)[1:]
    x, y = ttr @ (s[:, 3] + 0.5, s[:, 2] + 0.5)
    prof = dict(driver="GTiff", width=win.width, height=win.height, crs=CRS, transform=ttr, compress="deflate",
                tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(f"{stem}_seg.tif", "w", count=1, dtype="int32", nodata=0, **prof) as d:
        d.write(lbl, 1)
    rgb = np.stack([np.nan_to_num(np.clip((L[f"{b}_{t}"] - lo) / (hi - lo) * 254 + 1, 1, 255)).astype(np.uint8)
                    for t in ("apr", "wet", "late") for b, lo, hi in (("B11", .03, .38), ("B08", .05, .5), ("B04", .01, .2))])
    with rasterio.open(f"{stem}_rgb.tif", "w", count=9, dtype="uint8", nodata=0, interleave="band", **prof) as d:
        d.write(rgb)
    tmp = out / f"{r0}_{c0}.part.npz"
    np.savez(tmp, F=F, xy=np.c_[x, y], n=s[:, 0], elong=s[:, 1], names=np.array(names + [f"{k}_std" for k in STD_OF]))
    tmp.replace(stem.with_suffix(".npz"))
    return f"{n} đối tượng"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--s2", type=Path, nargs="+", required=True)
    ap.add_argument("--s1", type=Path, nargs="+", required=True)
    ap.add_argument("--dem", type=Path, required=True)
    ap.add_argument("--aoi", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--only", help="hàng_cột: chỉ chạy một ô")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    a.out.mkdir(parents=True, exist_ok=True)
    tr, w, h, geoms = grid(a.aoi)
    s2, s1 = by_date(a.s2), by_date(a.s1)
    miss = set(DRY + WET + (LATE,)) - set(s2)
    if miss:
        raise SystemExit(f"Thiếu ngày S2: {sorted(miss)}")
    todo = []
    for r0 in range(0, h, TILE):
        for c0 in range(0, w, TILE):
            win = Window(c0, r0, min(TILE, w - c0), min(TILE, h - r0))
            if (~geometry_mask(geoms, (win.height, win.width), rasterio.windows.transform(win, tr))).any():
                todo.append((r0, c0))
    if a.only:
        todo = [t for t in todo if f"{t[0]}_{t[1]}" == a.only]
    log.info("%d ô, S2 %s, S1 %d ngày", len(todo), sorted(s2), len(s1))
    with ProcessPoolExecutor(a.workers) as ex:
        for t, m in zip(todo, ex.map(work, [(s2, s1, a.dem, a.aoi, a.out, *t) for t in todo])):
            log.info("%s: %s", t, m)


if __name__ == "__main__":
    main()
