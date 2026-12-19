"""Phân loại có giám sát dựa trên đối tượng (OBIA) cho tệp chồng đặc trưng Điện Biên 2026.

Bảy lớp: 1 High density buildup (bề mặt xây dựng >= 60% đối tượng), 2 Low density buildup (20-60%),
3 Agriculture, 4 Forest-shrub (rừng, cây bụi, cỏ), 5 Water surface, 6 Urban green space,
7 Other land (đất trống, đá lộ, bãi cát, đất san lấp, mỏ).
Mọi lớp do mô hình phân từ ảnh. Dữ liệu ngoài ảnh chỉ để dựa vào: lô rừng 2024 là nhãn gợi ý (mẫu B ưu tiên),
ranh phường (--phuong) chỉ để đối chiếu, không đổi lớp. Để tách cây xanh đô thị với rừng, mỗi đối tượng có thêm
trung bình kênh phân đoạn trong vùng 2*CTX_RADIUS_M quanh nó (ngữ cảnh lấy từ ảnh).

Các bước: phân đoạn SLIC theo ô -> đặc trưng đối tượng (trung bình, độ lệch chuẩn mọi kênh, diện tích,
độ thuôn) -> nhãn đối tượng từ mẫu B (công cụ web) và raster nhãn lô rừng 2024 (tùy chọn, có kiểm tra độ thuần)
-> chia theo khối 5 km (cùng công thức băm với docs/index.html và gee/) -> Random Forest, kiểm định chéo
theo khối -> bản đồ phân loại COG uint8.

    python local/obia.py --stack D:/dienbien/dienbien_features_2026.tif ^
        --train data/samples/mau_B_2026.geojson --labels-a D:/dienbien/nhan_rung_2024.tif --out runs/2027-01_obia
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.vrt import WarpedVRT
import rasterio.warp
from rasterio.warp import transform_geom
from rasterio.windows import Window
from skimage.segmentation import slic
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold

log = logging.getLogger("obia")
CLASSES = list(range(1, 8))
URBAN_GREEN = 6
# shortcut: bán kính ngữ cảnh đặt theo quy ước; so 150, 300, 600 m bằng macro-F1 theo khối
CTX_RADIUS_M, CTX_CELL_M = 300.0, 100.0
SEG_BANDS = ["B04_med", "B08_med", "B11_med", "NDVI_med", "VV_asc_med", "VH_asc_med"]
BLOCK_M, TEST_PCT = 5000, 20          # phải khớp với docs/index.html và gee/dienbien_lulc_2026.js
PURITY_A, PURITY_B = 0.8, 0.7          # tỷ lệ tối thiểu của lớp trội trong đối tượng để nhận nhãn
# Nhãn lô rừng (2024) chỉ là gợi ý: bỏ nếu mô hình không thấy nó trên ảnh 2026 (xác suất ngoài fold của nhãn đó thấp).
# shortcut: ngưỡng 0,3 theo quy ước; báo số nhãn bị bỏ theo lớp, thử 0,2 / 0,4 trong phân tích độ nhạy
A_MIN_AGREE = 0.3


PARENT_FACTOR = 4                      # đối tượng cấp cha lớn gấp 4 lần cấp con (ngữ cảnh đa thang)
PALETTE = {1: "#c0262d", 2: "#f29a5c", 3: "#f2e266", 4: "#2e7d32", 5: "#3b82c4", 6: "#8fd16a", 7: "#bdb8ad"}  # khớp web, GEE


def segment(img: np.ndarray, valid: np.ndarray, target_px: float, compactness: float) -> np.ndarray:
    """SLIC trên ảnh đã chuẩn hóa (kênh, hàng, cột); trả nhãn liên tục 1..n, 0 là nodata."""
    if valid.sum() < 2:
        return np.zeros(valid.shape, np.int32)
    # không truyền mask: SLIC có mask khởi tạo tâm bằng k-means trên mọi điểm ảnh (O(điểm × đối tượng)), quá chậm ở 10 m;
    # khởi tạo lưới đều rồi xóa phần nodata. shortcut: đối tượng cắt mép nodata có thể nhỏ hơn mục tiêu
    lbl = slic(np.moveaxis(img, 0, -1), n_segments=max(1, int(valid.size / target_px)),
               compactness=compactness, start_label=1, channel_axis=-1)
    lbl[~valid] = 0
    # đánh số lại liên tục 1..n (0 giữ cho nodata) để hàng đặc trưng khớp đúng mã đối tượng
    return np.unique(np.concatenate([[0], lbl.ravel()]), return_inverse=True)[1][1:].reshape(lbl.shape).astype(np.int32)


def scale_for_seg(data: np.ndarray, seg_idx: list[int], lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Chuẩn hóa các kênh phân đoạn về 0..1 theo thang chung toàn ảnh."""
    return np.clip((data[[i - 1 for i in seg_idx]].astype(np.float32) - lo[:, None, None]) / (hi - lo)[:, None, None], 0, 1)


def blk_hash(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Mã băm khối 5 km (0..99) từ tọa độ UTM 48N; dưới TEST_PCT là khối kiểm tra."""
    bx, by = np.floor(x / BLOCK_M).astype(np.int64), np.floor(y / BLOCK_M).astype(np.int64)
    return np.abs((bx * 7919 + by * 104729) % 100)


def read_masked(src, idx, window) -> np.ma.MaskedArray:
    """Đọc kênh và che nodata; nhanh hơn read(masked=True) ~10 lần vì GDAL không phải đọc mặt nạ riêng từng kênh."""
    a = src.read(idx, window=window)
    return np.ma.masked_array(a, a == src.nodata if src.nodata is not None else False)


def seg_scaling(src: rasterio.DatasetReader, idx: list[int]) -> tuple[np.ndarray, np.ndarray]:
    """Phân vị 2 và 98 toàn ảnh của các kênh phân đoạn, đọc ở độ phân giải giảm 16 lần.

    Thang chung cho mọi ô, để cùng một bề mặt cho cùng đối tượng ở mọi nơi.
    """
    # đọc theo dải cả bề ngang rồi lấy 1/16: đọc giảm mẫu trực tiếp làm GDAL giải nén lại từng khối nhiều lần
    vals = [[] for _ in idx]
    for r0 in range(0, src.height, 512):
        a = read_masked(src, idx, Window(0, r0, src.width, min(512, src.height - r0)))[:, ::16, ::16]
        for v, b in zip(vals, a):
            v.append(b.compressed())
    lo = np.array([np.percentile(np.concatenate(v), 2) for v in vals])
    hi = np.array([np.percentile(np.concatenate(v), 98) for v in vals])
    return lo, np.where(hi > lo, hi, lo + 1)


def object_stats(lbl: np.ndarray, data: np.ndarray, n: int) -> np.ndarray:
    """Trung bình và độ lệch chuẩn từng kênh theo đối tượng; hàng i ứng với nhãn i (hàng 0 bỏ)."""
    flat = lbl.ravel()
    cnt = np.bincount(flat, minlength=n + 1).astype(float)
    cnt[cnt == 0] = np.nan
    out = []
    for band in data.reshape(data.shape[0], -1):
        b = band.astype(np.float64)
        m = np.bincount(flat, weights=b, minlength=n + 1) / cnt
        v = np.bincount(flat, weights=b * b, minlength=n + 1) / cnt - m * m
        out += [m, np.sqrt(np.clip(v, 0, None))]
    return np.stack(out, axis=1)


def shape_stats(lbl: np.ndarray, n: int) -> np.ndarray:
    """Diện tích (điểm ảnh), độ thuôn (tỷ số trục từ mômen bậc hai) và tâm (hàng, cột) theo đối tượng."""
    rr, cc = np.indices(lbl.shape)
    f = lbl.ravel()
    cnt = np.bincount(f, minlength=n + 1).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        s = lambda w: np.bincount(f, weights=w.ravel().astype(float), minlength=n + 1) / cnt  # noqa: E731
        mr, mc = s(rr), s(cc)
        vr, vc, cv = s(rr * rr) - mr ** 2, s(cc * cc) - mc ** 2, s(rr * cc) - mr * mc
        d = np.sqrt(((vr - vc) / 2) ** 2 + cv ** 2)
        l1, l2 = (vr + vc) / 2 + d, np.clip((vr + vc) / 2 - d, 1e-6, None)
        elong = np.sqrt(l1 / l2)
    return np.stack([cnt, elong, mr, mc], axis=1)


def label_counts(lbl: np.ndarray, lab: np.ndarray, n: int) -> np.ndarray:
    """Số điểm ảnh mỗi lớp 0..9 trong từng đối tượng (lab = 0 là chưa có nhãn)."""
    return np.bincount((lbl.astype(np.int64) * 10 + lab).ravel(), minlength=(n + 1) * 10).reshape(n + 1, 10)


def pick_label(counts: np.ndarray, purity: float, min_cover: float) -> np.ndarray:
    """Nhãn trội của mỗi đối tượng nếu đủ thuần và đủ phủ; ngược lại 0."""
    labeled = counts[:, 1:].sum(1)
    top = counts[:, 1:].argmax(1) + 1
    with np.errstate(invalid="ignore", divide="ignore"):
        ok = (counts[np.arange(len(counts)), top] / labeled >= purity) & (labeled / counts.sum(1) >= min_cover)
    return np.where(ok & (labeled > 0), top, 0)


def read_training(paths: list[Path], crs, transform, shape) -> np.ndarray:
    """Raster hóa mẫu B (GeoJSON EPSG:4326 từ công cụ web) lên lưới tệp chồng; 0 = không có mẫu."""
    shapes = []
    for p in paths:
        for f in json.loads(p.read_text(encoding="utf-8"))["features"]:
            pr = f.get("properties") or {}
            if pr.get("set", "B") != "B" or not pr.get("class"):
                continue
            c = int(pr["class"])
            if c not in CLASSES:
                raise ValueError(f"{p.name}: lớp {c} ngoài 1..{CLASSES[-1]}")
            shapes.append((transform_geom("EPSG:4326", crs, f["geometry"]), c))
    log.info("Mẫu B: %d đối tượng hình học", len(shapes))
    if not shapes:
        return np.zeros(shape, np.uint8)
    return rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype="uint8")


C_POINTS = {1: 50, 2: 60, 3: 100, 4: 120, 5: 50, 6: 50, 7: 50}   # tối thiểu 50 cho lớp hiếm


def write_sample_c(map_path: Path, csv_path: Path, seed: int) -> None:
    """Mẫu ngẫu nhiên phân tầng theo lớp bản đồ (tập C), CSV lon,lat,map_class để nhập vào công cụ web."""
    rng = np.random.default_rng(seed + 1)
    with rasterio.open(map_path) as r:
        m = r.read(1).ravel()
        rows = ["id,lon,lat,map_class"]
        for c, n in C_POINTS.items():
            idx = np.flatnonzero(m == c)
            pick = rng.choice(idx, min(n, len(idx)), replace=False)
            xs, ys = rasterio.transform.xy(r.transform, pick // r.width, pick % r.width)
            lon, lat = rasterio.warp.transform(r.crs, "EPSG:4326", xs, ys)
            rows += [f"C{c}_{i},{a:.7f},{b:.7f},{c}" for i, (a, b) in enumerate(zip(lon, lat))]
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def phuong_mask(path: Path, crs, transform, shape) -> np.ndarray:
    """Raster 0/1 của các phường (tên xã bắt đầu bằng "Phường") từ ranh_xa_dienbien_2025.geojson."""
    fs = [f for f in json.loads(path.read_text(encoding="utf-8"))["features"]
          if str((f.get("properties") or {}).get("xa", "")).strip().lower().startswith("phường")]
    if not fs:
        raise ValueError(f"{path.name}: không có xã nào tên bắt đầu bằng 'Phường'")
    log.info("Ranh đô thị: %d phường", len(fs))
    return rasterize([(transform_geom("EPSG:4326", crs, f["geometry"]), 1) for f in fs],
                     out_shape=shape, transform=transform, fill=0, dtype="uint8")


def image_context(xy: np.ndarray, area: np.ndarray, values: np.ndarray, radius_m: float = CTX_RADIUS_M) -> np.ndarray:
    """Trung bình có trọng số diện tích của các cột `values` trong vùng vuông cạnh 2*radius quanh tâm mỗi đối tượng.

    Gộp đối tượng vào ô lưới CTX_CELL_M theo tâm rồi cộng trượt; không phụ thuộc biên ô xử lý.
    """
    from scipy.ndimage import uniform_filter
    g = np.floor((xy - xy.min(0)) / CTX_CELL_M).astype(np.int64)
    shape = tuple(g.max(0) + 1)
    size = 2 * int(round(radius_m / CTX_CELL_M)) + 1
    tot = np.zeros(shape)
    np.add.at(tot, (g[:, 0], g[:, 1]), area)
    t = uniform_filter(tot, size, mode="constant")
    out = np.empty(values.shape, np.float32)
    for j in range(values.shape[1]):
        acc = np.zeros(shape)
        np.add.at(acc, (g[:, 0], g[:, 1]), area * values[:, j])
        out[:, j] = (uniform_filter(acc, size, mode="constant") / np.maximum(t, 1e-12))[g[:, 0], g[:, 1]]
    return out


def run(stack: Path, train: list[Path], labels_a: Path | None, out: Path, obj_ha: float = 1.0,
        compactness: float = 0.1, tile: int = 2048, trees: int = 300, max_per_class: int = 3000, seed: int = 42,
        phuong: Path | None = None, ctx_radius_m: float = CTX_RADIUS_M, exclude: tuple[str, ...] = ()) -> dict:
    """Chạy toàn bộ OBIA; trả về các chỉ số đã ghi vào metrics.json."""
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    with rasterio.open(stack) as src:
        if src.crs.to_epsg() != 32648:
            raise ValueError(f"Tệp chồng phải ở EPSG:32648 (hợp đồng kênh), đang là {src.crs}")
        all_names = list(src.descriptions)
        if None in all_names or not set(SEG_BANDS) <= set(all_names):
            raise ValueError(f"Tệp chồng thiếu mô tả kênh theo hợp đồng (cần {SEG_BANDS}); đang có {all_names}")
        # kênh phủ không kín tỉnh (vd S1 đi xuống) bị bỏ, vì một kênh thiếu làm cả điểm ảnh rơi khỏi phân đoạn
        use = [i for i, b in enumerate(all_names, 1) if not any(x in b for x in exclude)]
        names = [all_names[i - 1] for i in use]
        if not set(SEG_BANDS) <= set(names):
            raise ValueError(f"--exclude-bands bỏ mất kênh phân đoạn {SEG_BANDS}")
        seg_idx = [names.index(b) + 1 for b in SEG_BANDS]
        lo, hi = seg_scaling(src, [all_names.index(b) + 1 for b in SEG_BANDS])
        px_area_ha = abs(src.transform.a * src.transform.e) / 1e4
        target_px = obj_ha / px_area_ha
        lab_b = read_training(train, src.crs, src.transform, (src.height, src.width))
        a_src = WarpedVRT(rasterio.open(labels_a), crs=src.crs, transform=src.transform, width=src.width,
                          height=src.height, resampling=Resampling.nearest) if labels_a else None
        prof = src.profile | {"count": 1, "dtype": "int32", "nodata": 0, "compress": "deflate",
                              "tiled": True, "blockxsize": 512, "blockysize": 512, "BIGTIFF": "IF_SAFER"}
        feats, lab_obj, from_a, cen, offset = [], [], [], [], 0
        with rasterio.open(out / "segments.tif", "w", **prof) as seg_dst:
            # shortcut: đối tượng bị cắt ở biên ô (mỗi `tile` điểm ảnh); tăng --tile nếu đủ RAM hoặc chuyển sang phân đoạn có chồng lấn
            for r0 in range(0, src.height, tile):
                for c0 in range(0, src.width, tile):
                    win = Window(c0, r0, min(tile, src.width - c0), min(tile, src.height - r0))
                    data = read_masked(src, use, win)
                    valid = ~np.ma.getmaskarray(data).any(axis=0)
                    img = scale_for_seg(data.filled(0), seg_idx, lo, hi)
                    lbl = segment(img, valid, target_px, compactness)
                    n = int(lbl.max())
                    if n:
                        st = object_stats(lbl, data.filled(0), n)[1:]
                        sh = shape_stats(lbl, n)[1:]
                        # cấp cha: phân đoạn thô hơn trên cùng ô; mỗi đối tượng con lấy trung bình kênh của cha chứa tâm nó
                        par = segment(img, valid, target_px * PARENT_FACTOR, compactness)
                        pst = object_stats(par, data.filled(0), int(par.max()))[:, ::2]
                        rc = np.clip(np.round(sh[:, 2:4]).astype(int), 0, np.array(lbl.shape) - 1)
                        pid = par[rc[:, 0], rc[:, 1]]
                        # tâm rơi ra ngoài vùng hợp lệ (đối tượng lõm) thì dùng chính trung bình của đối tượng
                        pfeat = np.where((pid > 0)[:, None], pst[pid], st[:, ::2])
                        lb = lbb = pick_label(label_counts(lbl, lab_b[r0:r0 + win.height, c0:c0 + win.width], n), PURITY_B, 0.0)[1:]
                        if a_src is not None:
                            la = a_src.read(1, window=win)
                            la = np.where((la >= 1) & (la <= CLASSES[-1]), la, 0).astype(np.int64)
                            lb = np.where(lb > 0, lb, pick_label(label_counts(lbl, la, n), PURITY_A, 0.8)[1:])
                        xs, ys = rasterio.transform.xy(src.transform, sh[:, 2] + r0, sh[:, 3] + c0)
                        feats.append(np.column_stack([st, sh[:, :2], pfeat]).astype(np.float32))
                        lab_obj.append(lb)
                        from_a.append((lbb == 0) & (lb > 0))
                        cen.append(np.column_stack([xs, ys]))
                        log.info("Ô %d,%d: %d đối tượng", r0, c0, n)
                        lbl = np.where(lbl > 0, lbl + offset, 0)
                        offset += n
                    seg_dst.write(lbl[None], window=win)
            log.info("Phân đoạn xong: %d đối tượng (%.0f s)", offset, time.time() - t0)

        X, y, xy, from_a = np.concatenate(feats), np.concatenate(lab_obj), np.concatenate(cen), np.concatenate(from_a)
        feat_names = ([f"{b}_{s}" for b in names for s in ("mean", "std")] + ["area_px", "elongation"]
                      + [f"{b}_parent_mean" for b in names])
        ctx_cols = [feat_names.index(f"{b}_mean") for b in SEG_BANDS]
        X = np.hstack([X, image_context(xy, X[:, feat_names.index("area_px")], X[:, ctx_cols], ctx_radius_m)])
        feat_names += [f"{b}_ctx{int(ctx_radius_m)}m" for b in SEG_BANDS]
        h = blk_hash(xy[:, 0], xy[:, 1])
        bx = np.floor(xy[:, 0] / BLOCK_M).astype(np.int64) * 100000 + np.floor(xy[:, 1] / BLOCK_M).astype(np.int64)

        # Giới hạn số đối tượng mỗi lớp để lớp lớn (rừng) không áp đảo; kiểm tra lấy ở khối hash < TEST_PCT
        rng = np.random.default_rng(seed)
        lab_idx = np.flatnonzero(y > 0)
        sel = np.concatenate([rng.permutation(lab_idx[y[lab_idx] == c])[:max_per_class] for c in CLASSES])
        is_test = h[sel] < TEST_PCT
        tr, te = sel[~is_test], sel[is_test]
        if len(np.unique(y[tr])) < 2:
            raise ValueError("Cần đối tượng có nhãn của ít nhất 2 lớp trong khối huấn luyện")

        rf = lambda: RandomForestClassifier(n_estimators=trees, class_weight="balanced_subsample",  # noqa: E731
                                            n_jobs=-1, random_state=seed)
        cv, own = [], np.ones(len(tr))
        k = min(5, len(np.unique(bx[tr])))
        if k >= 2:   # kiểm định chéo theo khối: một khối không bao giờ vừa huấn luyện vừa kiểm định
            for a, b in GroupKFold(k).split(X[tr], y[tr], bx[tr]):
                m = rf().fit(X[tr][a], y[tr][a])
                cv.append(f1_score(y[tr][b], m.predict(X[tr][b]), average="macro"))
                pr, col = m.predict_proba(X[tr][b]), {c: i for i, c in enumerate(m.classes_)}
                # lớp vắng trong fold huấn luyện: không có bằng chứng, giữ nhãn
                own[b] = [pr[i, col[c]] if c in col else 1.0 for i, c in enumerate(y[tr][b])]
        drop = from_a[tr] & (own < A_MIN_AGREE)       # nhãn lô rừng mà ảnh 2026 không ủng hộ
        a_dropped = {int(c): int((y[tr][drop] == c).sum()) for c in CLASSES}
        tr = tr[~drop]
        log.info("Bỏ %d nhãn lô rừng không khớp ảnh 2026", int(drop.sum()))
        model = rf().fit(X[tr], y[tr])
        pred = np.zeros(offset + 1, np.uint8)
        for i in range(0, len(X), 200000):
            pred[1 + i:1 + i + 200000] = model.predict(X[i:i + 200000])
        ugs_out_ha = None
        if phuong is not None:      # chỉ đối chiếu: cây xanh đô thị ngoài phường là điểm cần xem lại, không sửa
            urban = phuong_mask(phuong, src.crs, src.transform, (src.height, src.width))
            r, c = rasterio.transform.rowcol(src.transform, xy[:, 0], xy[:, 1])
            in_ward = urban[np.clip(r, 0, src.height - 1), np.clip(c, 0, src.width - 1)] > 0
            out_w = (pred[1:] == URBAN_GREEN) & ~in_ward
            ugs_out_ha = float(X[out_w, feat_names.index("area_px")].sum() * px_area_ha)
            if ugs_out_ha:
                log.warning("Urban green space ngoài 3 phường: %.1f ha, xem lại trên ảnh", ugs_out_ha)

        metrics = {"n_objects": int(offset), "n_train_objects": int(len(tr)), "n_test_objects": int(len(te)),
                   "train_by_class": {int(c): int((y[tr] == c).sum()) for c in CLASSES},
                   "cv_macro_f1_mean": float(np.mean(cv)) if cv else None,
                   "cv_macro_f1_sd": float(np.std(cv)) if cv else None, "cv_folds": len(cv),
                   "importance_top20": sorted(zip(feat_names, model.feature_importances_.round(4).tolist()),
                                              key=lambda t: -t[1])[:20],
                   "urban_green_outside_ward_ha": ugs_out_ha,
                   "a_labels_dropped_by_class": a_dropped,
                   "params": {"obj_ha": obj_ha, "parent_factor": PARENT_FACTOR, "compactness": compactness, "ctx_radius_m": ctx_radius_m, "tile": tile, "trees": trees,
                              "seed": seed, "seg_bands": SEG_BANDS, "excluded_bands": [b for b in all_names if b not in names], "purity_a": PURITY_A, "purity_b": PURITY_B,
                              "a_min_agree": A_MIN_AGREE},
                   "note": "Chỉ số trên khối kiểm tra là mức khớp với nhãn lô rừng và mẫu B, chưa phải độ chính xác bản đồ (dùng mẫu C + olofsson.py)."}
        if len(te):
            p_te = pred[1 + te]
            metrics |= {"test_macro_f1": float(f1_score(y[te], p_te, average="macro")),
                        "test_oa": float((p_te == y[te]).mean()),
                        "test_confusion": confusion_matrix(y[te], p_te, labels=CLASSES).tolist()}
        else:
            log.warning("Không có đối tượng nhãn nào trong khối kiểm tra")

        cls_prof = prof | {"dtype": "uint8"}
        with rasterio.open(out / "segments.tif") as seg, rasterio.open(out / "lulc_obia_2026.tif", "w", **cls_prof) as dst:
            for _, win in seg.block_windows(1):
                dst.write(pred[seg.read(1, window=win)][None], window=win)
            dst.write_colormap(1, {0: (0, 0, 0, 0), **{c: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
                                                        for c, h in PALETTE.items()}})
        write_sample_c(out / "lulc_obia_2026.tif", out / "mau_C_phan_tang.csv", seed)
        area = np.bincount(pred[1:], weights=X[:, feat_names.index("area_px")], minlength=10) * px_area_ha
        metrics["map_area_ha_by_class"] = {int(c): round(float(area[c]), 2) for c in CLASSES}
        np.savez_compressed(out / "objects.npz", X=X, y=y, pred=pred[1:], xy=xy, blk_hash=h, feat_names=feat_names)
        (out / "area_by_class.csv").write_text("class,area_ha\n" + "".join(f"{c},{area[c]:.2f}\n" for c in CLASSES),
                                               encoding="utf-8")
        (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        log.info("Xong (%.0f s): %s", time.time() - t0, out)
        return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stack", type=Path, required=True)
    ap.add_argument("--train", type=Path, nargs="*", default=[], help="GeoJSON mẫu B xuất từ công cụ web")
    ap.add_argument("--labels-a", type=Path, help="raster nhãn 1..7 trên lưới tệp chồng, vd nhan_rung_2024.tif từ lô rừng; tùy chọn")
    ap.add_argument("--phuong", type=Path, help="ranh_xa_dienbien_2025.geojson: chỉ đối chiếu (diện tích Urban green space ngoài phường), không đổi lớp")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--obj-ha", type=float, default=1.0, help="kích thước đối tượng trung bình (ha); thử 0.5, 1, 2")
    ap.add_argument("--compactness", type=float, default=0.1)
    ap.add_argument("--tile", type=int, default=2048, help="giảm nếu thiếu RAM (khoảng 0,3 GB mỗi 1024² với 34 kênh int16; ảnh 10 m toàn tỉnh nên giữ 2048)")
    ap.add_argument("--trees", type=int, default=300)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--exclude-bands", nargs="*", default=[], metavar="CHUOI",
                    help="bỏ kênh có tên chứa chuỗi này, vd _desc_ khi S1 đi xuống không phủ kín tỉnh")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if not a.train and not a.labels_a:
        ap.error("cần --train hoặc --labels-a")
    # bộ đệm GDAL phải chứa trọn một hàng khối của ô (57 kênh xen điểm ảnh: ~0,5 GB/ô 2048), nếu không mỗi kênh giải nén lại cả ô
    with rasterio.Env(GDAL_CACHEMAX=2048):
        m = run(a.stack, a.train, a.labels_a, a.out, a.obj_ha, a.compactness, a.tile, a.trees, seed=a.seed,
                phuong=a.phuong, exclude=tuple(a.exclude_bands))
    print(json.dumps({k: m[k] for k in ("n_objects", "n_train_objects", "cv_macro_f1_mean", "cv_macro_f1_sd")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
