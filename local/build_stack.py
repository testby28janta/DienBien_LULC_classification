"""Dựng tệp chồng đặc trưng 2026 (34 kênh, 10 m, int16) theo "Hợp đồng kênh" trong README.

Đầu vào là ảnh Kaggle KVNC đã cắt vùng: S2 L2A (13 kênh, có SCL), S1 RTC gamma0 tuyến tính (vv, vh, nodata 0)
tách thư mục hướng lên và hướng xuống, cùng DEM ALOS AW3D30 (một tệp, hoặc ghép sẵn bằng gdalbuildvrt).
Lưới ra: EPSG:32648, 10 m, khung ranh tỉnh làm tròn ra bội số 10 m; ngoài ranh tỉnh là nodata.

    python local/build_stack.py --s2 D:/kvnc/sentinel_2 --s1-asc D:/kvnc/sentinel_1_asc26 --s1-desc D:/kvnc/sentinel_1 \
        --dem D:/dem/alos_dienbien.vrt --aoi D:/dienbien/ranh_tinh_dienbien_2025.geojson --out D:/dienbien/dienbien_features_2026.tif
"""
from __future__ import annotations

import argparse
import json
import logging
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds, transform_geom
from rasterio.windows import Window

log = logging.getLogger("build_stack")
CRS, RES, NODATA = "EPSG:32648", 10.0, -32768
S2_BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
SCL_BAD = (0, 1, 3, 8, 9, 10)                 # không dữ liệu, bão hòa, bóng mây, mây vừa, mây dày, mây ti
S2_OFFSET = -1000.0                          # BOA_ADD_OFFSET, processing baseline từ 04.00
INDICES = ["NDVI", "MNDWI", "NDBI", "NDRE", "BSI"]
S1_STATS = ["VV_{d}_med", "VH_{d}_med", "VHVV_{d}_med", "VV_{d}_p10", "VH_{d}_p10", "VV_{d}_p90", "VH_{d}_p90"]
NAMES = ([f"{b}_med" for b in S2_BANDS] + [f"{i}_med" for i in INDICES] + ["S2_n"]
         + [s.format(d="asc") for s in S1_STATS] + [s.format(d="desc") for s in S1_STATS]
         + ["elev", "slope", "northness", "eastness"])
# mùa khô (tùy chọn, --s2-dry/--s1-asc-dry): ghép sau 34 kênh trên để chỉ số kênh cũ không đổi
DRY_NAMES = ([f"{b}_dry" for b in S2_BANDS] + [f"{i}_dry" for i in INDICES] + ["S2_n_dry"]
             + [s.format(d="ascdry") for s in S1_STATS])


def grid(aoi: Path) -> tuple[rasterio.Affine, int, int, list]:
    """Lưới 10 m bao ranh tỉnh, gốc là bội số của 10 m (trùng lưới ảnh Kaggle)."""
    fc = json.loads(aoi.read_text(encoding="utf-8"))
    geoms = [transform_geom("EPSG:4326", CRS, f["geometry"]) for f in fc["features"]]
    xs = [c[0] for g in geoms for c in _coords(g)]
    ys = [c[1] for g in geoms for c in _coords(g)]
    x0, y1 = math.floor(min(xs) / RES) * RES, math.ceil(max(ys) / RES) * RES
    w, h = math.ceil((max(xs) - x0) / RES), math.ceil((y1 - min(ys)) / RES)
    return from_origin(x0, y1, RES, RES), w, h, geoms


def _coords(g: dict):
    t = g["type"]
    rings = [g["coordinates"]] if t == "Polygon" else g["coordinates"] if t == "MultiPolygon" else []
    return [p for poly in rings for ring in poly for p in ring]


def band_by_name(src, name: str) -> int:
    """Chỉ số kênh (1-based) theo mô tả, không phân biệt hoa thường."""
    d = [(s or "").lower() for s in src.descriptions]
    if name.lower() not in d:
        raise ValueError(f"{src.name}: không có kênh {name}, có {src.descriptions}")
    return d.index(name.lower()) + 1


def read_on_grid(path: Path, names: list[str], tr, w, h, win: Window, resampling=Resampling.nearest):
    """Đọc các kênh theo tên trên cửa sổ của lưới ra; None nếu tệp không phủ cửa sổ."""
    with rasterio.open(path) as src:
        bounds = rasterio.windows.bounds(win, tr)
        b = transform_bounds(src.crs, CRS, *src.bounds)
        if b[0] >= bounds[2] or b[2] <= bounds[0] or b[1] >= bounds[3] or b[3] <= bounds[1]:
            return None
        idx = [band_by_name(src, n) for n in names]
        if src.crs == CRS and src.res == (RES, RES) and abs((src.transform.c - tr.c) / RES % 1) < 1e-6 \
                and abs((src.transform.f - tr.f) / RES % 1) < 1e-6:
            # cùng lưới 10 m (ảnh Kaggle): đọc thẳng cửa sổ, không nội suy lại
            sw = rasterio.windows.from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
            a = src.read(idx, window=sw, boundless=True, fill_value=src.nodata or 0).astype(np.float32)
            if src.nodata is not None and src.nodata != 0:
                a[a == src.nodata] = 0
            return a
        with WarpedVRT(src, crs=CRS, transform=tr, width=w, height=h, resampling=resampling,
                       src_nodata=src.nodata if src.nodata is not None else 0, nodata=0) as vrt:
            return vrt.read(idx, window=win).astype(np.float32)


def nanquantile0(x: np.ndarray, qs: tuple[float, ...]) -> list[np.ndarray]:
    """Phân vị (nội suy tuyến tính như numpy) theo trục 0, bỏ NaN; nhanh hơn np.nanpercentile nhiều lần."""
    x = np.sort(x, axis=0)                                # NaN dồn về cuối
    n = np.isfinite(x).sum(0)
    out = []
    for q in qs:
        pos = q * np.maximum(n - 1, 0)
        lo = np.floor(pos).astype(np.int64)
        hi = np.minimum(lo + 1, np.maximum(n - 1, 0))
        a = np.take_along_axis(x, lo[None], 0)[0]
        b = np.take_along_axis(x, hi[None], 0)[0]
        out.append(np.where(n > 0, a + (b - a) * (pos - lo), np.nan))
    return out


def nd(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return (a - b) / (a + b)


def s2_block(files: list[Path], tr, w, h, win) -> tuple[dict, np.ndarray]:
    """Trung vị phản xạ S2 trên quan sát hợp lệ (che theo SCL), chỉ số trên ảnh trung vị, số quan sát."""
    stack = []
    for f in files:
        a = read_on_grid(f, S2_BANDS + ["SCL"], tr, w, h, win)
        if a is None:
            continue
        bad = np.isin(a[-1], SCL_BAD) | (a[:-1] <= 0).any(0)
        refl = (a[:-1] + S2_OFFSET) / 10000.0
        refl[:, bad] = np.nan
        stack.append(refl)
    if not stack:
        shape = (win.height, win.width)
        return {b: np.full(shape, np.nan, np.float32) for b in S2_BANDS}, np.zeros(shape, np.int16)
    s = np.stack(stack)                                  # (t, band, y, x)
    n = np.isfinite(s[:, 0]).sum(0).astype(np.int16)
    med = nanquantile0(s, (0.5,))[0]
    return dict(zip(S2_BANDS, med)), n


def s1_block(files: list[Path], tr, w, h, win, d: str) -> dict:
    """Trung vị, phân vị 10, 90 theo thời gian trên giá trị tuyến tính, rồi đổi sang dB."""
    vv, vh = [], []
    for f in files:
        a = read_on_grid(f, ["vv", "vh"], tr, w, h, win)
        if a is None:
            continue
        a[a <= 0] = np.nan
        vv.append(a[0])
        vh.append(a[1])
    shape = (win.height, win.width)
    if not vv:
        return {s.format(d=d): np.full(shape, np.nan, np.float32) for s in S1_STATS}
    p = {"VV": nanquantile0(np.stack(vv), (0.5, 0.1, 0.9))}
    del vv
    p["VH"] = nanquantile0(np.stack(vh), (0.5, 0.1, 0.9))
    db = lambda x: 10 * np.log10(x)  # noqa: E731
    out = {f"VV_{d}_med": db(p["VV"][0]), f"VH_{d}_med": db(p["VH"][0]),
           f"VV_{d}_p10": db(p["VV"][1]), f"VH_{d}_p10": db(p["VH"][1]),
           f"VV_{d}_p90": db(p["VV"][2]), f"VH_{d}_p90": db(p["VH"][2])}
    out[f"VHVV_{d}_med"] = out[f"VH_{d}_med"] - out[f"VV_{d}_med"]
    return out


def dem_block(dem: Path, tr, w, h, win) -> dict:
    """Độ cao song tuyến về 10 m; độ dốc, northness, eastness từ ô có viền 1 điểm ảnh để không lệch ở biên ô."""
    # lưới mở rộng 1 điểm ảnh mỗi phía, nên cửa sổ có viền luôn nằm trong lưới
    tr_pad = tr @ rasterio.Affine.translation(-1, -1)
    with rasterio.open(dem) as src, WarpedVRT(src, crs=CRS, transform=tr_pad, width=w + 2, height=h + 2,
                                              resampling=Resampling.bilinear, dtype="float32", nodata=np.nan) as vrt:
        z = vrt.read(1, window=Window(win.col_off, win.row_off, win.width + 2, win.height + 2)).astype(np.float64)
    gy, gx = np.gradient(z, RES)                         # gy theo chiều hàng (xuống phía nam)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    aspect = np.arctan2(-gx, gy)                         # 0 = hướng bắc, chiều kim đồng hồ
    c = (slice(1, -1), slice(1, -1))
    return {"elev": z[c], "slope": slope[c], "northness": np.cos(aspect)[c], "eastness": np.sin(aspect)[c]}


SCALE = {**{f"{b}_{s}": 10000 for b in S2_BANDS + INDICES for s in ("med", "dry")}, "S2_n": 1, "S2_n_dry": 1,
         **{s.format(d=d): 100 for s in S1_STATS for d in ("asc", "desc", "ascdry")},
         "elev": 1, "slope": 100, "northness": 10000, "eastness": 10000}


IMG_NAMES, DEM_NAMES = NAMES[:-4], NAMES[-4:]


def s2_feats(med: dict, suf: str) -> dict:
    """Trung vị các kênh S2 và 5 chỉ số, tên kênh có hậu tố suf (med hoặc dry)."""
    v = {f"{b}_{suf}": med[b] for b in S2_BANDS}
    v.update({f"NDVI_{suf}": nd(med["B08"], med["B04"]), f"MNDWI_{suf}": nd(med["B03"], med["B11"]),
              f"NDBI_{suf}": nd(med["B11"], med["B08"]), f"NDRE_{suf}": nd(med["B08"], med["B05"]),
              f"BSI_{suf}": nd(med["B11"] + med["B04"], med["B08"] + med["B02"])})
    return v


def _write_tile(path: Path, blk: np.ndarray, names: list[str], win: Window, tr) -> None:
    prof = dict(driver="GTiff", width=win.width, height=win.height, count=len(names), dtype="int16", crs=CRS,
                transform=rasterio.windows.transform(win, tr), nodata=NODATA, compress="deflate", predictor=2)
    tmp = path.with_suffix(".part")
    with rasterio.open(tmp, "w", **prof) as d:
        d.write(blk)
    tmp.replace(path)                                   # ô dở dang không bao giờ mang tên tệp xong


def _to_int16(v: dict, names: list[str], inside: np.ndarray) -> np.ndarray:
    blk = np.empty((len(names), *inside.shape), np.int16)
    for j, name in enumerate(names):
        x = np.asarray(v[name], np.float64) * SCALE[name]
        blk[j] = np.where(np.isfinite(x) & inside, np.clip(np.round(np.nan_to_num(x)), -32767, 32767), NODATA)
    return blk


def run(s2: list[Path], s1_asc: list[Path], s1_desc: list[Path], dem: Path | None, aoi: Path, out: Path,
        tile: int = 2048, worker: int = 0, workers: int = 1,
        s2_dry: list[Path] | None = None, s1_asc_dry: list[Path] | None = None) -> dict | None:
    """Tính từng ô vào thư mục <out>_tiles (chạy lại thì bỏ qua ô đã xong), rồi ghép thành tệp chồng 34 kênh.

    Phần ảnh (30 kênh) và phần địa hình (4 kênh) là hai tệp riêng mỗi ô, nên có thể chạy phần ảnh trước khi có DEM.
    Trả thống kê khi đã ghép, None khi còn thiếu DEM.
    """
    tr, w, h, geoms = grid(aoi)
    work = out.parent / (out.stem + "_tiles")
    work.mkdir(parents=True, exist_ok=True)
    log.info("Lưới %d x %d điểm ảnh, %d S2, %d S1 asc, %d S1 desc", w, h, len(s2), len(s1_asc), len(s1_desc))
    wins = []
    for r0 in range(0, h, tile):
        for c0 in range(0, w, tile):
            win = Window(c0, r0, min(tile, w - c0), min(tile, h - r0))
            inside = ~geometry_mask(geoms, out_shape=(win.height, win.width), transform=rasterio.windows.transform(win, tr))
            if not inside.any():
                continue
            wins.append(win)
            if (len(wins) - 1) % workers != worker:          # chia ô cho nhiều tiến trình chạy song song
                continue
            fi, fd, fy = (work / f"{r0}_{c0}_{k}.tif" for k in ("img", "dem", "dry"))
            if not fi.exists():
                med, n = s2_block(s2, tr, w, h, win)
                v = {**s2_feats(med, "med"), "S2_n": n}
                v.update(s1_block(s1_asc, tr, w, h, win, "asc"))
                v.update(s1_block(s1_desc, tr, w, h, win, "desc"))
                blk = _to_int16(v, IMG_NAMES, inside)
                blk[IMG_NAMES.index("S2_n")] = np.where(inside, n, NODATA)
                _write_tile(fi, blk, IMG_NAMES, win, tr)
                log.info("Ô ảnh %d,%d xong", win.row_off, win.col_off)
            if s2_dry and not fy.exists():
                med, n = s2_block(s2_dry, tr, w, h, win)
                v = {**s2_feats(med, "dry"), "S2_n_dry": n, **s1_block(s1_asc_dry, tr, w, h, win, "ascdry")}
                blk = _to_int16(v, DRY_NAMES, inside)
                blk[DRY_NAMES.index("S2_n_dry")] = np.where(inside, n, NODATA)
                _write_tile(fy, blk, DRY_NAMES, win, tr)
                log.info("Ô mùa khô %d,%d xong", win.row_off, win.col_off)
            if dem is not None and not fd.exists():
                _write_tile(fd, _to_int16(dem_block(dem, tr, w, h, win), DEM_NAMES, inside), DEM_NAMES, win, tr)
    if workers > 1:
        log.info("Tiến trình %d/%d xong phần của mình; chạy lại một tiến trình (mặc định) để ghép", worker, workers)
        return None
    if dem is None:
        log.info("Chưa có DEM: đã xong phần ảnh của %d ô, chạy lại với --dem để ghép", len(wins))
        return None
    names = NAMES + (DRY_NAMES if s2_dry else [])
    prof = dict(driver="GTiff", width=w, height=h, count=len(names), dtype="int16", crs=CRS, transform=tr,
                nodata=NODATA, tiled=True, blockxsize=512, blockysize=512, compress="deflate", predictor=2,
                BIGTIFF="IF_SAFER")
    n_valid = n_aoi = n_no_s2 = 0
    with rasterio.open(out, "w", **prof) as dst:
        for i, name in enumerate(names, 1):
            dst.set_band_description(i, name)
        for win in wins:
            parts = ("img", "dem", "dry") if s2_dry else ("img", "dem")
            blk = np.concatenate([rasterio.open(work / f"{win.row_off}_{win.col_off}_{k}.tif").read() for k in parts])
            dst.write(blk, window=win)
            inside = blk[NAMES.index("S2_n")] != NODATA
            n_aoi += int(inside.sum())
            n_valid += int((inside & (blk != NODATA).all(0)).sum())
            n_no_s2 += int((inside & (blk[NAMES.index("S2_n")] == 0)).sum())
    stats = {"pixels_in_aoi": n_aoi, "pixels_all_bands_valid": n_valid, "pixels_without_s2": n_no_s2,
             "bands": names, "s2_offset": S2_OFFSET, "scl_masked": list(SCL_BAD)}
    out.with_suffix(".json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    if n_aoi and n_valid / n_aoi < 0.9:
        log.warning("Chỉ %.1f%% điểm ảnh trong tỉnh đủ %d kênh; xem pixels_without_s2", 100 * n_valid / n_aoi, len(names))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--s2", type=Path, required=True, help="thư mục GeoTIFF S2 L2A (kênh B01..B12, SCL)")
    ap.add_argument("--s1-asc", type=Path, required=True, help="thư mục GeoTIFF S1 RTC hướng lên")
    ap.add_argument("--s1-desc", type=Path, required=True, help="thư mục GeoTIFF S1 RTC hướng xuống")
    ap.add_argument("--dem", type=Path, help="DEM ALOS AW3D30 (tệp hoặc VRT ghép 6 ô); bỏ trống thì chỉ tính phần ảnh")
    ap.add_argument("--aoi", type=Path, required=True, help="ranh_tinh_dienbien_2025.geojson")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--s2-dry", type=Path, help="thư mục S2 L2A mùa khô (vd tháng 1-4); thêm 16 kênh *_dry")
    ap.add_argument("--s1-asc-dry", type=Path, help="thư mục S1 RTC hướng lên mùa khô; thêm 7 kênh *_ascdry_*")
    ap.add_argument("--tile", type=int, default=2048)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if bool(a.s2_dry) != bool(a.s1_asc_dry):
        ap.error("--s2-dry và --s1-asc-dry phải đi cùng nhau")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    tif = lambda d: sorted(d.glob("*.tif"))  # noqa: E731
    s1_desc = [p for p in tif(a.s1_desc) if "_asc_" not in p.name]   # thư mục sentinel_1/ của bộ clean chỉ có hướng xuống
    stats = run(tif(a.s2), tif(a.s1_asc), s1_desc, a.dem, a.aoi, a.out, a.tile, a.worker, a.workers,
                tif(a.s2_dry) if a.s2_dry else None, tif(a.s1_asc_dry) if a.s1_asc_dry else None)
    if stats:
        print(json.dumps({k: v for k, v in stats.items() if k != "bands"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
