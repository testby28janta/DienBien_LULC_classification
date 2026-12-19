"""Huấn luyện lại trên phân đoạn đã có (segments.tif + objects.npz của obia.py), không phân đoạn lại.

Dùng khi đổi nhãn (mẫu B mới, chia lớp rừng) hoặc thêm kênh đặc trưng (vd radar theo tháng) mà giữ
nguyên đối tượng. Rừng (lớp 4 từ nhãn lô) được chia theo mã loại rừng 2024 thành 4 nhóm mà ảnh 2026 tách được:

    4 Rừng tự nhiên núi đất (mã 1-39), 8 Rừng tự nhiên núi đá (40-52),
    9 Rừng tre nứa và hỗn giao (53-64), 10 Rừng trồng (65-76).

Nhãn lô vẫn chỉ là gợi ý: bỏ nếu xác suất ngoài fold < A_MIN_AGREE (như obia.py).

    python local/retrain.py --run D:/dienbien/obia_final --train data/samples/mau_B_*.geojson ^
        --labels-a D:/dienbien/nhan_rung_2024_loc.tif --maldlr D:/dienbien/maldlr_2024.tif ^
        --extra D:/dienbien/s1_vh_mua_kho.tif --out D:/dienbien/obia_10lop
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold

from obia import A_MIN_AGREE, BLOCK_M, C_POINTS, PURITY_A, PURITY_B, TEST_PCT, pick_label, read_training, write_sample_c

log = logging.getLogger("retrain")
CLASSES = list(range(1, 11))
NAMES = {1: "Đô thị", 2: "Nông nghiệp", 3: "Cây công nghiệp", 4: "Rừng tự nhiên núi đất", 5: "Cây bụi-cỏ",
         6: "Mặt nước", 7: "Đất khác", 8: "Rừng tự nhiên núi đá", 9: "Rừng tre nứa, hỗn giao", 10: "Rừng trồng"}
PALETTE = {1: "#c0262d", 2: "#f2e266", 3: "#e08a1e", 4: "#2e7d32", 5: "#a3cf6e", 6: "#3b82c4", 7: "#bdb8ad",
           8: "#7a8b3a", 9: "#26a69a", 10: "#8e5bb5"}  # khớp make_tiles.py, docs/index.html
FOREST_GROUPS = {4: (1, 39), 8: (40, 52), 9: (53, 64), 10: (65, 76)}   # khoảng mã loại rừng (TT 33/2018)
K = 16                                                                  # số ô đếm mỗi đối tượng (lớp 0..15)
STRIP = 1024
PRIOR_POWERS = (0.0, 0.25, 0.5, 0.75, 1.0)


def forest_subclass(maldlr: np.ndarray) -> np.ndarray:
    """Mã loại rừng -> lớp rừng con (4, 8, 9, 10); mã ngoài rừng -> 0."""
    out = np.zeros(maldlr.shape, np.int64)
    for c, (lo, hi) in FOREST_GROUPS.items():
        out[(maldlr >= lo) & (maldlr <= hi)] = c
    return out


def object_tables(seg_path: Path, n: int, lab_b: np.ndarray, a_path: Path | None, maldlr_path: Path | None,
                  extra: list[Path]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[str]]:
    """Đếm nhãn B, nhãn A, nhóm rừng và trung bình kênh thêm theo đối tượng, đọc theo dải."""
    cb, ca, cf = (np.zeros((n + 1) * K, np.int64) for _ in range(3))
    srcs = [rasterio.open(p) for p in extra]
    names = [f"{d or f'{p.stem}_{i}'}_mean" for s, p in zip(srcs, extra) for i, d in enumerate(s.descriptions, 1)]
    nodata = [s.nodata for s in srcs for _ in range(s.count)]
    sums, cnts = np.zeros((len(names), n + 1)), np.zeros((len(names), n + 1))
    a_src = rasterio.open(a_path) if a_path else None
    f_src = rasterio.open(maldlr_path) if maldlr_path else None
    with rasterio.open(seg_path) as sg:
        for r0 in range(0, sg.height, STRIP):
            win = Window(0, r0, sg.width, min(STRIP, sg.height - r0))
            lb = sg.read(1, window=win).astype(np.int64).ravel()
            k = lb > 0
            cb += np.bincount(lb[k] * K + lab_b[r0:r0 + win.height].ravel()[k], minlength=cb.size)
            if a_src:
                la = a_src.read(1, window=win).astype(np.int64).ravel()
                la = np.where((la >= 1) & (la <= 7), la, 0)
                ca += np.bincount(lb[k] * K + la[k], minlength=ca.size)
            if f_src:
                ca_f = forest_subclass(f_src.read(1, window=win).ravel())
                cf += np.bincount(lb[k] * K + ca_f[k], minlength=cf.size)
            j = 0
            for s in srcs:
                a = s.read(window=win).reshape(s.count, -1)
                for b in range(s.count):
                    ok = k & (a[b] != nodata[j]) if nodata[j] is not None else k
                    sums[j] += np.bincount(lb[ok], weights=a[b][ok], minlength=n + 1)
                    cnts[j] += np.bincount(lb[ok], minlength=n + 1)
                    j += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        means = np.where(cnts > 0, sums / cnts, np.nan)[:, 1:].T
    return cb.reshape(-1, K), ca.reshape(-1, K), cf.reshape(-1, K), means, names


def fill_missing(m: np.ndarray) -> np.ndarray:
    """NaN (đối tượng ngoài vùng phủ của kênh thêm) -> trung vị cột; thêm một cột cờ thiếu."""
    miss = np.isnan(m).any(1, keepdims=True)
    med = np.nanmedian(m, axis=0)
    return np.hstack([np.where(np.isnan(m), med, m), miss.astype(m.dtype)])


def run(run_dir: Path, train: list[Path], labels_a: Path | None, maldlr: Path | None, extra: list[Path], out: Path,
        trees: int = 300, max_per_class: int = 3000, seed: int = 42) -> dict:
    """Gán nhãn lại, thêm đặc trưng, huấn luyện, dự đoán và ghi bản đồ; trả về các chỉ số."""
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run_dir / "objects.npz", allow_pickle=True)
    X, xy, h, feat_names = z["X"], z["xy"], z["blk_hash"], list(z["feat_names"])
    n = len(X)
    with rasterio.open(run_dir / "segments.tif") as sg:
        crs, transform, shape, prof = sg.crs, sg.transform, sg.shape, sg.profile
        px_area_ha = abs(transform.a * transform.e) / 1e4
    lab_b = read_training(train, crs, transform, shape)
    cb, ca, cf, means, extra_names = object_tables(run_dir / "segments.tif", n, lab_b, labels_a, maldlr, extra)
    del lab_b
    yb = pick_label(cb, PURITY_B, 0.0)[1:]
    ya = pick_label(ca, PURITY_A, 0.8)[1:] if labels_a else np.zeros(n, np.int64)
    if maldlr:   # rừng từ nhãn lô -> nhóm rừng trội trong đối tượng; không có mã rừng thì giữ lớp 4
        sub = cf[1:, 1:].argmax(1) + 1
        ya = np.where((ya == 4) & (cf[1:, 1:].sum(1) > 0), sub, ya)
    y = np.where(yb > 0, yb, ya)
    from_a = (yb == 0) & (y > 0)
    if extra_names:
        X = np.hstack([X, fill_missing(means).astype(np.float32)])
        feat_names += extra_names + ["extra_missing"]
    bx = np.floor(xy[:, 0] / BLOCK_M).astype(np.int64) * 100000 + np.floor(xy[:, 1] / BLOCK_M).astype(np.int64)

    rng = np.random.default_rng(seed)
    lab_idx = np.flatnonzero(y > 0)
    sel = np.concatenate([rng.permutation(lab_idx[y[lab_idx] == c])[:max_per_class] for c in CLASSES])
    is_test = h[sel] < TEST_PCT
    tr, te = sel[~is_test], sel[is_test]
    rf = lambda: RandomForestClassifier(n_estimators=trees, class_weight="balanced_subsample",  # noqa: E731
                                        n_jobs=-1, random_state=seed)
    cv, own = [], np.ones(len(tr))
    for a, b in GroupKFold(5).split(X[tr], y[tr], bx[tr]):
        m = rf().fit(X[tr][a], y[tr][a])
        cv.append(f1_score(y[tr][b], m.predict(X[tr][b]), average="macro"))
        pr, col = m.predict_proba(X[tr][b]), {c: i for i, c in enumerate(m.classes_)}
        own[b] = [pr[i, col[c]] if c in col else 1.0 for i, c in enumerate(y[tr][b])]
    drop = from_a[tr] & (own < A_MIN_AGREE)
    a_dropped = {int(c): int((y[tr][drop] == c).sum()) for c in CLASSES}
    tr = tr[~drop]
    model = rf().fit(X[tr], y[tr])
    # Huấn luyện cân bằng lớp coi các lớp rừng con như nhau về tần suất, trong khi rừng núi đá, tre nứa, rừng trồng
    # hiếm hơn nhiều so với rừng tự nhiên núi đất. Nhân xác suất các lớp rừng con với (tỷ lệ gốc / tỷ lệ huấn luyện)^k
    # (Saerens et al. 2002, có làm mềm vì xác suất RF chưa hiệu chỉnh); k chọn trong PRIOR_POWERS sao cho tỷ lệ
    # diện tích các lớp rừng con trên bản đồ gần nhất với tỷ lệ của nhãn lô (gợi ý, không phải ảnh).
    fc = [i for i, c in enumerate(model.classes_) if c in FOREST_GROUPS]
    cnt = np.array([(y == model.classes_[i]).sum() for i in fc], float)
    area_px = X[:, feat_names.index("area_px")]
    proba = np.concatenate([model.predict_proba(X[i:i + 200000]).astype(np.float32) for i in range(0, n, 200000)])
    best, trials = None, {}
    for k in PRIOR_POWERS:
        prior = np.ones(len(model.classes_))
        prior[fc] = (cnt / cnt.mean()) ** k
        p = model.classes_[(proba * prior).argmax(1)]
        a = np.array([area_px[p == model.classes_[i]].sum() for i in fc])
        gap = float(np.abs(a / max(a.sum(), 1) - cnt / cnt.sum()).sum())
        trials[k] = {"gap": round(gap, 4), "area_ha": dict(zip(map(int, model.classes_[fc]), (a * px_area_ha).round(0).tolist()))}
        if best is None or gap < best[0]:
            best = (gap, k, p, prior)
    _, k_best, p, prior = best
    del proba
    pred = np.zeros(n + 1, np.uint8)
    pred[1:] = p
    p_te = pred[1 + te]
    area = np.bincount(pred[1:], weights=X[:, feat_names.index("area_px")], minlength=len(CLASSES) + 1) * px_area_ha
    metrics = {"n_objects": n, "n_train_objects": int(len(tr)), "n_test_objects": int(len(te)),
               "classes": {c: NAMES[c] for c in CLASSES},
               "train_by_class": {int(c): int((y[tr] == c).sum()) for c in CLASSES},
               "cv_macro_f1_mean": float(np.mean(cv)), "cv_macro_f1_sd": float(np.std(cv)),
               "test_macro_f1": float(f1_score(y[te], p_te, average="macro")),
               "test_f1_by_class": dict(zip(map(int, CLASSES), f1_score(y[te], p_te, labels=CLASSES, average=None, zero_division=0).round(3).tolist())),
               "test_confusion": confusion_matrix(y[te], p_te, labels=CLASSES).tolist(),
               "a_labels_dropped_by_class": a_dropped, "forest_prior_power": k_best, "forest_prior": dict(zip(map(int, model.classes_), prior.round(3).tolist())), "forest_prior_trials": trials, "extra_features": extra_names,
               "importance_top20": sorted(zip(feat_names, model.feature_importances_.round(4).tolist()), key=lambda t: -t[1])[:20],
               "map_area_ha_by_class": {int(c): round(float(area[c]), 2) for c in CLASSES},
               "note": "Chỉ số kiểm định là mức khớp với nhãn lô và mẫu B, chưa phải độ chính xác bản đồ."}
    cls_prof = prof | {"dtype": "uint8", "nodata": 0}
    with rasterio.open(run_dir / "segments.tif") as seg, rasterio.open(out / "lulc_obia_2026.tif", "w", **cls_prof) as dst:
        for _, win in seg.block_windows(1):
            dst.write(pred[seg.read(1, window=win)][None], window=win)
        dst.write_colormap(1, {0: (0, 0, 0, 0), **{c: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
                                                    for c, v in PALETTE.items()}})
    write_sample_c(out / "lulc_obia_2026.tif", out / "mau_C_phan_tang.csv", seed, {**C_POINTS, 8: 50, 9: 50, 10: 50})
    np.savez_compressed(out / "objects.npz", X=X, y=y, pred=pred[1:], xy=xy, blk_hash=h, feat_names=feat_names)
    (out / "area_by_class.csv").write_text("class,area_ha\n" + "".join(f"{c},{area[c]:.2f}\n" for c in CLASSES),
                                           encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Xong (%.0f s): %s", time.time() - t0, out)
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True, help="thư mục obia.py có segments.tif, objects.npz")
    ap.add_argument("--train", type=Path, nargs="*", default=[])
    ap.add_argument("--labels-a", type=Path)
    ap.add_argument("--maldlr", type=Path, help="raster mã loại rừng 2024 (để chia lớp rừng)")
    ap.add_argument("--extra", type=Path, nargs="*", default=[], help="raster kênh thêm, cùng lưới với segments.tif")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--trees", type=int, default=300)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    with rasterio.Env(GDAL_CACHEMAX=2048):
        m = run(a.run, a.train, a.labels_a, a.maldlr, a.extra, a.out, a.trees)
    print(json.dumps({k: m[k] for k in ("cv_macro_f1_mean", "test_f1_by_class", "map_area_ha_by_class")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
