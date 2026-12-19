"""Sinh mẫu B ứng viên tự động từ ảnh 2026 (hai mùa), theo quy tắc phổ trên từng điểm ảnh rồi gộp theo đối tượng.

Chỉ cho các lớp không có nhãn gợi ý từ lô rừng: 1, 2, 5, 6, 7. Đầu ra là GeoJSON mẫu B (thuộc tính interp="auto")
để nhập vào công cụ web, người giải đoán xóa ứng viên sai rồi mới dùng huấn luyện. Ngưỡng là giả định, ghi trong
tệp đầu ra; không dùng làm mẫu C.

    python local/auto_label.py --stack dienbien_features_2026_2mua.tif --segments runs/x/segments.tif \
        --labels-a nhan_rung_2024.tif --out data/samples/mau_B_auto.geojson
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.warp import transform_geom
from rasterio.windows import Window
from scipy.ndimage import uniform_filter
from shapely.geometry import mapping, shape

log = logging.getLogger("auto_label")
NEED = ["NDVI_med", "NDVI_dry", "BSI_med", "BSI_dry", "VV_asc_med", "VV_ascdry_med", "slope"]
# ngưỡng trên giá trị đã nhân hệ số của hợp đồng kênh (chỉ số × 10000, dB × 100, độ × 100)
T = {"imp_ndvi": 3500, "imp_vv": -700, "imp_slope": 1500, "water_vv": -1600, "water_ndvi": 1500,
     "green_ndvi_med": 6000, "green_ndvi_dry": 5000, "bare_ndvi": 2500, "bare_bsi": 500}
CTX_CELL, CTX_CELLS = 10, 7          # bề mặt cứng quanh đối tượng: lưới 100 m, cửa sổ 7 × 7 ô (~700 m)
MAX_PER_CLASS, BLOCK_M = 300, 5000
MAX_PER_BLOCK = {1: 3, 2: 3, 5: 3, 6: 10, 7: 5}   # cây xanh đô thị chỉ có ở vài thị trấn, nên cho nhiều hơn mỗi khối


def pixel_flags(b: dict) -> dict:
    """Cờ từng điểm ảnh: bề mặt cứng, nước, cây xanh, đất trống (cả hai mùa)."""
    vv = np.maximum(b["VV_asc_med"], b["VV_ascdry_med"])
    imp = (b["NDVI_med"] < T["imp_ndvi"]) & (b["NDVI_dry"] < T["imp_ndvi"]) & (vv > T["imp_vv"]) & (b["slope"] < T["imp_slope"])
    water = ((b["VV_asc_med"] < T["water_vv"]) & (b["VV_ascdry_med"] < T["water_vv"])
             & (b["NDVI_med"] < T["water_ndvi"]) & (b["NDVI_dry"] < T["water_ndvi"]))
    green = (b["NDVI_med"] > T["green_ndvi_med"]) & (b["NDVI_dry"] > T["green_ndvi_dry"])
    bare = ((b["NDVI_med"] < T["bare_ndvi"]) & (b["NDVI_dry"] < T["bare_ndvi"]) & (b["BSI_med"] > T["bare_bsi"])
            & (b["BSI_dry"] > T["bare_bsi"]) & ~imp & ~water)
    return {"imp": imp, "water": water, "green": green, "bare": bare}


def rule_class(f: dict, ctx: np.ndarray, agri: np.ndarray) -> np.ndarray:
    """Lớp ứng viên của từng đối tượng từ tỷ lệ điểm ảnh; 0 = không chắc, bỏ."""
    c = np.zeros(len(ctx), np.uint8)
    c[(f["bare"] >= 0.6) & (f["imp"] < 0.1) & ~agri] = 7
    c[(f["green"] >= 0.8) & (ctx >= 0.25)] = 6
    c[(f["imp"] >= 0.25) & (f["imp"] <= 0.55) & (ctx >= 0.08)] = 2   # xa ngưỡng 20%/60% để bớt nhầm
    c[f["imp"] >= 0.6] = 1
    c[f["water"] >= 0.8] = 5
    return c


def run(stack: Path, segments: Path, labels_a: Path | None, out: Path, seed: int = 42, tile: int = 2048) -> dict:
    with rasterio.open(stack) as s, rasterio.open(segments) as g:
        names = list(s.descriptions)
        idx = [names.index(n) + 1 for n in NEED]
        lab = rasterio.open(labels_a) if labels_a else None
        n_obj = json.loads((segments.parent / "metrics.json").read_text(encoding="utf-8"))["n_objects"] + 1
        H, W = s.height, s.width
        acc = {k: np.zeros(n_obj) for k in ("imp", "water", "green", "bare", "n", "row", "col", "agri")}
        cw = W // CTX_CELL + 1
        ctx = np.zeros((H // CTX_CELL + 1) * cw)
        cnt = np.zeros_like(ctx)
        # lượt 1: cộng điểm ảnh theo đối tượng và theo ô 100 m
        for r0 in range(0, H, tile):
            for c0 in range(0, W, tile):
                win = Window(c0, r0, min(tile, W - c0), min(tile, H - r0))
                seg = g.read(1, window=win).astype(np.int64)
                if not seg.any():
                    continue
                a = s.read(idx, window=win)
                ok = (a != s.nodata).all(0) & (seg > 0)
                fl = pixel_flags(dict(zip(NEED, a.astype(np.int32))))
                rr, cc = np.nonzero(ok)
                ids = seg[ok]
                w = {**{k: v[ok] for k, v in fl.items()}, "n": np.ones(len(ids)), "row": rr + r0, "col": cc + c0}
                if lab is not None:
                    w["agri"] = lab.read(1, window=win)[ok] == 3
                for k, v in w.items():
                    acc[k] += np.bincount(ids, v.astype(np.float64), minlength=n_obj)
                cell = (rr + r0) // CTX_CELL * cw + (cc + c0) // CTX_CELL
                ctx += np.bincount(cell, fl["imp"][ok].astype(np.float64), minlength=len(ctx))
                cnt += np.bincount(cell, minlength=len(ctx))
        ctx, cnt = ctx.reshape(-1, cw), cnt.reshape(-1, cw)
        ctxm = uniform_filter(ctx, CTX_CELLS) / np.maximum(uniform_filter(cnt, CTX_CELLS), 1e-6)
        n = np.maximum(acc["n"], 1)
        f = {k: acc[k] / n for k in ("imp", "water", "green", "bare")}
        row, col = acc["row"] / n, acc["col"] / n
        oc = ctxm[(row // CTX_CELL).astype(int), (col // CTX_CELL).astype(int)]
        agri = acc["agri"] / n > 0.5
        cls = rule_class(f, oc, agri)
        cls[acc["n"] < 30] = 0                                  # đối tượng quá nhỏ hoặc gần hết nodata
        # rải đều: tối đa MAX_PER_BLOCK mỗi khối 5 km, rồi MAX_PER_CLASS mỗi lớp
        rng = np.random.default_rng(seed)
        x, y = rasterio.transform.xy(s.transform, row, col)
        blk = (np.floor(np.asarray(x) / BLOCK_M) * 1e4 + np.floor(np.asarray(y) / BLOCK_M)).astype(np.int64)
        keep = {}
        for c in (1, 2, 5, 6, 7):
            cand = rng.permutation(np.nonzero(cls == c)[0])
            seen, chosen = {}, []
            for i in cand:
                if seen.get(blk[i], 0) < MAX_PER_BLOCK[c]:
                    seen[blk[i]] = seen.get(blk[i], 0) + 1
                    chosen.append(i)
                if len(chosen) == MAX_PER_CLASS:
                    break
            keep.update({int(i): c for i in chosen})
            log.info("Lớp %d: %d đối tượng đạt quy tắc, lấy %d", c, int((cls == c).sum()), len(chosen))
        # lượt 2: vẽ đa giác các đối tượng được chọn
        feats = []
        sel = np.zeros(n_obj, bool)
        sel[list(keep)] = True
        for r0 in range(0, H, tile):
            for c0 in range(0, W, tile):
                win = Window(c0, r0, min(tile, W - c0), min(tile, H - r0))
                seg = g.read(1, window=win)
                m = sel[np.clip(seg, 0, n_obj - 1)] & (seg > 0)
                if not m.any():
                    continue
                best = {}
                for geom, v in shapes(seg.astype(np.int32), mask=m, transform=rasterio.windows.transform(win, s.transform)):
                    p = shape(geom)
                    if p.area > best.get(int(v), (0, None))[0]:
                        best[int(v)] = (p.area, p)
                for i, (_, p) in best.items():
                    p = p.simplify(5).exterior
                    gj = transform_geom(s.crs, "EPSG:4326", mapping(shape({"type": "Polygon", "coordinates": [p.coords]})))
                    note = f"auto: imp={f['imp'][i]:.2f} water={f['water'][i]:.2f} green={f['green'][i]:.2f} bare={f['bare'][i]:.2f} ctx={oc[i]:.2f}"
                    feats.append({"type": "Feature", "geometry": gj, "properties": {
                        "set": "B", "class": keep[i], "conf": 2, "interp": "auto", "note": note, "obj_id": i}})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"type": "FeatureCollection", "features": feats, "thresholds": T}, ensure_ascii=False),
                   encoding="utf-8")
    counts = {c: sum(1 for v in keep.values() if v == c) for c in (1, 2, 5, 6, 7)}
    log.info("Ghi %d đa giác ứng viên vào %s", len(feats), out)
    return counts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stack", type=Path, required=True, help="tệp chồng có kênh mùa khô (*_dry, *_ascdry_*)")
    ap.add_argument("--segments", type=Path, required=True, help="segments.tif của một lần chạy obia.py")
    ap.add_argument("--labels-a", type=Path, help="nhãn gợi ý lô rừng: không lấy đất trống trên đất nông nghiệp")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(run(a.stack, a.segments, a.labels_a, a.out, a.seed)))


if __name__ == "__main__":
    main()
