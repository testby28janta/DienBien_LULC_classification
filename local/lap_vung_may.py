"""Lấp phần tỉnh chưa có lớp vì mây mùa mưa (không có quan sát S2 hợp lệ 22/9–28/11/2026).

Những điểm ảnh đó không được phân đoạn ở obia.py (cần đủ kênh mùa mưa). Ở đây chúng được phân đoạn riêng
trên ảnh mùa khô và S1 (SLIC, cùng kích thước đối tượng), rồi phân loại bằng Random Forest học từ chính các
đối tượng có nhãn của bản đồ chính nhưng chỉ dùng kênh mà vùng mây có (S2 mùa khô, S1 hướng lên, địa hình).
Bỏ đặc trưng cấp cha và ngữ cảnh 600 m cho gọn. Phần còn lại của bản đồ giữ nguyên.

    python local/lap_vung_may.py --stack D:/dienbien/dienbien_features_2026_2mua.tif --run D:/dienbien/v4 ^
        --aoi docs/data/ranh_tinh.geojson --out D:/dienbien/v5
"""
from __future__ import annotations

import argparse
import json
from contextlib import nullcontext
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from rasterio.windows import Window
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold

from obia import BLOCK_M, object_stats, read_masked, scale_for_seg, seg_scaling, segment, shape_stats

log = logging.getLogger("lap_vung_may")
SEG_BANDS_DRY = ["B04_dry", "B08_dry", "B11_dry", "NDVI_dry", "VV_asc_med", "VH_asc_med"]
TILE = 2048


def gap_bands(names: list[str]) -> list[str]:
    """Kênh dùng được ở vùng mây: bỏ S2 mùa mưa (`*_med` không phải S1, và S2_n) và S1 hướng xuống."""
    return [b for b in names if "_desc_" not in b and b != "S2_n"
            and not (b.endswith("_med") and not b.startswith(("VV_", "VH_", "VHVV_")))]


def run(stack: Path, run_dir: Path, aoi: Path, out: Path, obj_ha: float = 1.0, compactness: float = 0.5,
        trees: int = 300, max_per_class: int = 3000, seed: int = 42) -> dict:
    """Huấn luyện mô hình kênh mùa khô, phân đoạn và phân loại vùng mây, ghi bản đồ đã lấp."""
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run_dir / "objects.npz", allow_pickle=True)
    fn = [str(f) for f in z["feat_names"]]
    with rasterio.open(stack) as src:
        names = list(src.descriptions)
        bands = gap_bands(names)
        cols = [fn.index(f"{b}_{s}") for b in bands for s in ("mean", "std")] + [fn.index("area_px"), fn.index("elongation")]
        X, y, xy = z["X"][:, cols], z["y"], z["xy"]

        rng = np.random.default_rng(seed)
        lab = np.flatnonzero(y > 0)
        sel = np.concatenate([rng.permutation(lab[y[lab] == c])[:max_per_class] for c in np.unique(y[lab])])
        bx = np.floor(xy[sel, 0] / BLOCK_M).astype(np.int64) * 100000 + np.floor(xy[sel, 1] / BLOCK_M).astype(np.int64)
        rf = lambda: RandomForestClassifier(n_estimators=trees, class_weight="balanced_subsample",  # noqa: E731
                                            n_jobs=-1, random_state=seed)
        cv = [f1_score(y[sel][b], rf().fit(X[sel][a], y[sel][a]).predict(X[sel][b]), average="macro")
              for a, b in GroupKFold(5).split(X[sel], y[sel], bx)]
        model = rf().fit(X[sel], y[sel])
        log.info("Mô hình kênh mùa khô: %d đặc trưng, macro-F1 kiểm định khối %.3f", len(cols), np.mean(cv))

        g = json.loads(aoi.read_text(encoding="utf-8"))
        inside = rasterize([(transform_geom("EPSG:4326", src.crs, f["geometry"]), 1) for f in g["features"]],
                           out_shape=(src.height, src.width), transform=src.transform, dtype="uint8").astype(bool)
        idx = [names.index(b) + 1 for b in bands]
        seg_pos = [bands.index(b) + 1 for b in SEG_BANDS_DRY]
        lo, hi = seg_scaling(src, [names.index(b) + 1 for b in SEG_BANDS_DRY])
        target_px = obj_ha * 1e4 / abs(src.transform.a * src.transform.e)
        tc_in = run_dir / "tin_cay.tif"   # có thì chép sang và điền độ tin cậy cho phần lấp
        with rasterio.open(run_dir / "lulc_obia_2026.tif") as m, \
                (rasterio.open(tc_in) if tc_in.exists() else nullcontext()) as tci:
            prof, cmap = m.profile, m.colormap(1)
            with rasterio.open(out / "lulc_obia_2026.tif", "w", **prof) as dst, \
                    (rasterio.open(out / "tin_cay.tif", "w", **tci.profile) if tci else nullcontext()) as tco:
                if tco:
                    tco.descriptions = tci.descriptions
                filled = np.zeros(256)
                n_obj = 0
                for r0 in range(0, src.height, TILE):
                    for c0 in range(0, src.width, TILE):
                        win = Window(c0, r0, min(TILE, src.width - c0), min(TILE, src.height - r0))
                        mp = m.read(1, window=win)
                        tc = tci.read(window=win) if tci else None
                        data = read_masked(src, idx, win)
                        gap = (mp == 0) & inside[r0:r0 + win.height, c0:c0 + win.width] & ~np.ma.getmaskarray(data).any(0)
                        if gap.sum() >= 50:
                            lbl = segment(scale_for_seg(data.filled(0), seg_pos, lo, hi), gap, target_px, compactness)
                            n = int(lbl.max())
                            if n:
                                xg = np.column_stack([object_stats(lbl, data.filled(0), n)[1:], shape_stats(lbl, n)[1:, :2]])
                                pr = model.predict_proba(xg)
                                r2 = pr.copy()
                                r2[np.arange(len(pr)), pr.argmax(1)] = -1
                                o = np.column_stack([pr.argmax(1), r2.argmax(1)])   # argmax như model.predict
                                p = np.concatenate([[0], model.classes_[o[:, 0]]]).astype(np.uint8)
                                mp = np.where(lbl > 0, p[lbl], mp)
                                if tc is not None:
                                    sec = np.concatenate([[0], model.classes_[o[:, 1]]]).astype(np.uint8)
                                    mg = np.concatenate([[0], np.round(100 * (pr[np.arange(len(pr)), o[:, 0]] - pr[np.arange(len(pr)), o[:, 1]]))]).astype(np.uint8)
                                    tc = np.stack([np.where(lbl > 0, sec[lbl], tc[0]), np.where(lbl > 0, mg[lbl], tc[1])])
                                filled += np.bincount(p[lbl[lbl > 0]], minlength=256)
                                n_obj += n
                        dst.write(mp[None], window=win)
                        if tco:
                            tco.write(tc, window=win)
                dst.write_colormap(1, cmap)
    px_ha = abs(src.transform.a * src.transform.e) / 1e4
    with rasterio.open(out / "lulc_obia_2026.tif") as r:
        a = r.read(1)
    area = np.bincount(a[inside], minlength=8) * px_ha
    (out / "area_by_class.csv").write_text("class,area_ha\n" + "".join(f"{c},{area[c]:.2f}\n" for c in range(1, 8)),
                                           encoding="utf-8")
    metrics = {"gap_model_cv_macro_f1_mean": float(np.mean(cv)), "gap_model_cv_macro_f1_sd": float(np.std(cv)),
               "gap_model_features": len(cols), "gap_objects": n_obj,
               "gap_filled_ha_by_class": {c: round(float(filled[c] * px_ha), 1) for c in range(1, 8)},
               "still_unmapped_in_province_ha": round(float(area[0]), 1),
               "map_area_ha_by_class": {c: round(float(area[c]), 1) for c in range(1, 8)}}
    (out / "metrics_lap_vung_may.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stack", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True, help="thư mục bản đồ chính (lulc_obia_2026.tif, objects.npz)")
    ap.add_argument("--aoi", type=Path, required=True, help="ranh tỉnh GeoJSON EPSG:4326")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    with rasterio.Env(GDAL_CACHEMAX=2048):
        print(json.dumps(run(a.stack, a.run, a.aoi, a.out), ensure_ascii=False))


if __name__ == "__main__":
    main()
