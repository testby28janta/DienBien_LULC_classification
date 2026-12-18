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
import warnings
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
        with WarpedVRT(src, crs=CRS, transform=tr, width=w, height=h, resampling=resampling,
                       src_nodata=src.nodata if src.nodata is not None else 0, nodata=0) as vrt:
            return vrt.read(idx, window=win).astype(np.float32)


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
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # điểm ảnh không có quan sát nào
        med = np.nanmedian(s, axis=0)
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
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        V, H = np.stack(vv), np.stack(vh)
        p = {k: np.nanpercentile(x, (50, 10, 90), axis=0) for k, x in (("VV", V), ("VH", H))}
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


SCALE = {**{f"{b}_med": 10000 for b in S2_BANDS}, **{f"{i}_med": 10000 for i in INDICES}, "S2_n": 1,
         **{s.format(d=d): 100 for s in S1_STATS for d in ("asc", "desc")},
         "elev": 1, "slope": 100, "northness": 10000, "eastness": 10000}


def run(s2: list[Path], s1_asc: list[Path], s1_desc: list[Path], dem: Path, aoi: Path, out: Path,
        tile: int = 2048) -> dict:
    """Ghi tệp chồng 34 kênh; trả thống kê số điểm ảnh hợp lệ để ghi nhật ký."""
    tr, w, h, geoms = grid(aoi)
    log.info("Lưới %d x %d điểm ảnh, %d S2, %d S1 asc, %d S1 desc", w, h, len(s2), len(s1_asc), len(s1_desc))
    prof = dict(driver="GTiff", width=w, height=h, count=len(NAMES), dtype="int16", crs=CRS, transform=tr,
                nodata=NODATA, tiled=True, blockxsize=512, blockysize=512, compress="deflate", predictor=2,
                BIGTIFF="IF_SAFER")
    n_valid, n_aoi, n_no_s2 = 0, 0, 0
    with rasterio.open(out, "w", **prof) as dst:
        for i, name in enumerate(NAMES, 1):
            dst.set_band_description(i, name)
        for r0 in range(0, h, tile):
            for c0 in range(0, w, tile):
                win = Window(c0, r0, min(tile, w - c0), min(tile, h - r0))
                inside = ~geometry_mask(geoms, out_shape=(win.height, win.width),
                                        transform=rasterio.windows.transform(win, tr))
                if not inside.any():
                    continue
                med, n = s2_block(s2, tr, w, h, win)
                v = {**{f"{b}_med": med[b] for b in S2_BANDS}, "S2_n": n}
                v.update({"NDVI_med": nd(med["B08"], med["B04"]), "MNDWI_med": nd(med["B03"], med["B11"]),
                          "NDBI_med": nd(med["B11"], med["B08"]), "NDRE_med": nd(med["B08"], med["B05"]),
                          "BSI_med": nd(med["B11"] + med["B04"], med["B08"] + med["B02"])})
                v.update(s1_block(s1_asc, tr, w, h, win, "asc"))
                v.update(s1_block(s1_desc, tr, w, h, win, "desc"))
                v.update(dem_block(dem, tr, w, h, win))
                blk = np.empty((len(NAMES), win.height, win.width), np.int16)
                for j, name in enumerate(NAMES):
                    x = np.asarray(v[name], np.float64) * SCALE[name]
                    ok = np.isfinite(x) & inside
                    blk[j] = np.where(ok, np.clip(np.round(np.nan_to_num(x)), -32767, 32767), NODATA)
                blk[NAMES.index("S2_n")] = np.where(inside, n, NODATA)
                dst.write(blk, window=win)
                n_aoi += int(inside.sum())
                n_valid += int((inside & (blk != NODATA).all(0)).sum())
                n_no_s2 += int((inside & (n == 0)).sum())
                log.info("Ô %d,%d xong", r0, c0)
    stats = {"pixels_in_aoi": n_aoi, "pixels_all_bands_valid": n_valid, "pixels_without_s2": n_no_s2,
             "bands": NAMES, "s2_offset": S2_OFFSET, "scl_masked": list(SCL_BAD)}
    out.with_suffix(".json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    if n_aoi and n_valid / n_aoi < 0.9:
        log.warning("Chỉ %.1f%% điểm ảnh trong tỉnh đủ 34 kênh; xem pixels_without_s2", 100 * n_valid / n_aoi)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--s2", type=Path, required=True, help="thư mục GeoTIFF S2 L2A (kênh B01..B12, SCL)")
    ap.add_argument("--s1-asc", type=Path, required=True, help="thư mục GeoTIFF S1 RTC hướng lên")
    ap.add_argument("--s1-desc", type=Path, required=True, help="thư mục GeoTIFF S1 RTC hướng xuống")
    ap.add_argument("--dem", type=Path, required=True, help="DEM ALOS AW3D30 (tệp hoặc VRT ghép 6 ô)")
    ap.add_argument("--aoi", type=Path, required=True, help="ranh_tinh_dienbien_2025.geojson")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tile", type=int, default=2048)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    tif = lambda d: sorted(d.glob("*.tif"))  # noqa: E731
    s1_desc = [p for p in tif(a.s1_desc) if "_asc_" not in p.name]   # thư mục sentinel_1/ của bộ clean chỉ có hướng xuống
    stats = run(tif(a.s2), tif(a.s1_asc), s1_desc, a.dem, a.aoi, a.out, a.tile)
    print(json.dumps({k: v for k, v in stats.items() if k != "bands"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
