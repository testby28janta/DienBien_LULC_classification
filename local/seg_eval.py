"""Chọn tham số phân đoạn (kích thước đối tượng, compactness) trước khi chạy obia.py.

Hai thước đo trên các cửa sổ mẫu ngẫu nhiên của tệp chồng:
- Không cần tham chiếu (Johnson & Xie 2011): phương sai trong đối tượng có trọng số diện tích (V, càng nhỏ
  càng đồng nhất) và Moran's I giữa các đối tượng kề nhau (MI, càng nhỏ càng tách biệt); chuẩn hóa trong
  từng cửa sổ, GS = V_norm + MI_norm, GS nhỏ nhất là tốt nhất.
- Có tham chiếu (Clinton et al. 2010), nếu có đa giác mẫu B: OverSeg, UnderSeg và D = sqrt((O² + U²)/2).

    python local/seg_eval.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson ^
        --out runs/2027-01_seg_eval
"""
from __future__ import annotations

import argparse
import itertools
import json
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from rasterio.windows import Window

from obia import SEG_BANDS, read_masked, scale_for_seg, seg_scaling, segment

log = logging.getLogger("seg_eval")


def weighted_variance(lbl: np.ndarray, img: np.ndarray) -> float:
    """Phương sai trong đối tượng, trọng số theo diện tích, trung bình qua các kênh (Johnson & Xie 2011)."""
    f, n = lbl.ravel(), int(lbl.max())
    cnt = np.bincount(f, minlength=n + 1)[1:].astype(float)
    v = []
    for b in img.reshape(img.shape[0], -1):
        m = np.bincount(f, weights=b, minlength=n + 1)[1:] / cnt
        var = np.bincount(f, weights=b * b, minlength=n + 1)[1:] / cnt - m * m
        v.append(np.sum(cnt * np.clip(var, 0, None)) / cnt.sum())
    return float(np.mean(v))


def adjacency(lbl: np.ndarray) -> np.ndarray:
    """Các cặp đối tượng kề nhau (4 hướng), mỗi cặp một lần, bỏ nhãn 0."""
    pairs = np.concatenate([np.stack([lbl[:, :-1].ravel(), lbl[:, 1:].ravel()], 1),
                            np.stack([lbl[:-1, :].ravel(), lbl[1:, :].ravel()], 1)])
    pairs = pairs[(pairs[:, 0] != pairs[:, 1]) & (pairs > 0).all(1)]
    return np.unique(np.sort(pairs, 1), axis=0)


def morans_i(lbl: np.ndarray, img: np.ndarray) -> float:
    """Moran's I toàn cục của giá trị trung bình đối tượng, trọng số kề nhị phân, trung bình qua các kênh."""
    f, n = lbl.ravel(), int(lbl.max())
    cnt = np.bincount(f, minlength=n + 1).astype(float)
    pairs = adjacency(lbl)
    if n < 3 or not len(pairs):
        return float("nan")
    out = []
    for b in img.reshape(img.shape[0], -1):
        z = (np.bincount(f, weights=b, minlength=n + 1) / np.where(cnt > 0, cnt, 1))[1:]
        z = z - z.mean()
        den = np.sum(z * z)
        if den == 0:
            continue
        num = 2 * np.sum(z[pairs[:, 0] - 1] * z[pairs[:, 1] - 1])   # trọng số đối xứng: mỗi cặp tính hai chiều
        out.append(n / (2 * len(pairs)) * num / den)
    return float(np.mean(out)) if out else float("nan")


def clinton(lbl: np.ndarray, ref: np.ndarray) -> tuple[float, float, float]:
    """OverSeg, UnderSeg, D trung bình theo đa giác tham chiếu (ref: mã đa giác, 0 = không có)."""
    m = (ref > 0) & (lbl > 0)
    if not m.any():
        return (float("nan"),) * 3
    r, s = ref[m].astype(np.int64), lbl[m].astype(np.int64)
    key, inter = np.unique(r * (int(lbl.max()) + 1) + s, return_counts=True)
    rid, sid = key // (int(lbl.max()) + 1), key % (int(lbl.max()) + 1)
    best = {}
    for a, b, c in zip(rid, sid, inter):                     # đối tượng giao lớn nhất với mỗi đa giác
        if c > best.get(a, (0, 0))[1]:
            best[a] = (b, c)
    r_area, s_area = np.bincount(ref.ravel()), np.bincount(lbl.ravel())
    o = np.array([1 - c / r_area[a] for a, (b, c) in best.items()])
    u = np.array([1 - c / s_area[b] for a, (b, c) in best.items()])
    return float(o.mean()), float(u.mean()), float(np.sqrt((o ** 2 + u ** 2) / 2).mean())


def run(stack: Path, train: list[Path], out: Path, obj_ha: list[float], compactness: list[float],
        n_windows: int = 8, size: int = 512, seed: int = 42) -> list[dict]:
    """Đánh giá mọi tổ hợp tham số trên cùng các cửa sổ; ghi seg_eval.csv và trả về các hàng."""
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    with rasterio.open(stack) as src:
        names = list(src.descriptions)
        seg_idx = [names.index(b) + 1 for b in SEG_BANDS]
        lo, hi = seg_scaling(src, seg_idx)
        px_ha = abs(src.transform.a * src.transform.e) / 1e4
        feats = [f for p in train for f in json.loads(p.read_text(encoding="utf-8"))["features"]
                 if f["geometry"]["type"] == "Polygon" and (f.get("properties") or {}).get("set", "B") == "B"]
        polys = [(transform_geom("EPSG:4326", src.crs, f["geometry"]), i + 1) for i, f in enumerate(feats)]  # mã duy nhất qua mọi tệp
        size = min(size, src.width, src.height)
        rows, tries = [], 0
        while len({r["window"] for r in rows}) < n_windows and tries < 50 * n_windows:
            tries += 1
            win = Window(int(rng.integers(0, src.width - size + 1)), int(rng.integers(0, src.height - size + 1)), size, size)
            data = read_masked(src, None, win)
            valid = ~np.ma.getmaskarray(data).any(axis=0)
            if valid.mean() < 0.9:                            # bỏ cửa sổ nhiều nodata
                continue
            img = scale_for_seg(data.filled(0), seg_idx, lo, hi)
            ref = rasterize(polys, out_shape=valid.shape, transform=src.window_transform(win), fill=0,
                            dtype="int32") if polys else np.zeros(valid.shape, np.int32)
            wid = f"{win.col_off}_{win.row_off}"
            for ha, c in itertools.product(obj_ha, compactness):
                lbl = segment(img, valid, ha / px_ha, c)
                rows.append({"window": wid, "obj_ha": ha, "compactness": c, "n_obj": int(lbl.max()),
                             "V": weighted_variance(lbl, img), "MI": morans_i(lbl, img), **dict(zip(("over", "under", "D"), clinton(lbl, ref)))})
    if not rows:
        raise ValueError("Không tìm được cửa sổ đủ dữ liệu hợp lệ")
    for wid in {r["window"] for r in rows}:                   # chuẩn hóa V, MI trong từng cửa sổ
        rw = [r for r in rows if r["window"] == wid]
        for k in ("V", "MI"):
            v = np.array([r[k] for r in rw])
            span = np.nanmax(v) - np.nanmin(v)
            for r, x in zip(rw, v):
                r[k + "_norm"] = 0.0 if span == 0 else float((x - np.nanmin(v)) / span)
        for r in rw:
            r["GS"] = r["V_norm"] + r["MI_norm"]
    keys = ["obj_ha", "compactness"]
    summary = []
    for ha, c in itertools.product(obj_ha, compactness):
        rr = [r for r in rows if r["obj_ha"] == ha and r["compactness"] == c]
        summary.append({"obj_ha": ha, "compactness": c, **{k: float(np.nanmean([r[k] for r in rr]))
                        for k in ("n_obj", "V", "MI", "GS", "over", "under", "D")}})
    head = keys + ["n_obj", "V", "MI", "GS", "over", "under", "D"]
    (out / "seg_eval.csv").write_text(",".join(head) + "\n" + "".join(
        ",".join(f"{s[k]:.4f}" if isinstance(s[k], float) else str(s[k]) for k in head) + "\n" for s in summary), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stack", type=Path, required=True)
    ap.add_argument("--train", type=Path, nargs="*", default=[], help="GeoJSON mẫu B; chỉ đa giác được dùng làm tham chiếu")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--obj-ha", type=float, nargs="+", default=[0.25, 0.5, 1, 2, 4])
    ap.add_argument("--compactness", type=float, nargs="+", default=[0.05, 0.1, 0.5])
    ap.add_argument("--windows", type=int, default=8)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    summary = run(a.stack, a.train, a.out, a.obj_ha, a.compactness, a.windows)
    best_gs = min(summary, key=lambda s: s["GS"])
    print(f"GS nhỏ nhất (không tham chiếu): obj_ha={best_gs['obj_ha']}, compactness={best_gs['compactness']}")
    with_ref = [s for s in summary if np.isfinite(s["D"])]
    if with_ref:
        best_d = min(with_ref, key=lambda s: s["D"])
        print(f"D nhỏ nhất (theo đa giác mẫu B): obj_ha={best_d['obj_ha']}, compactness={best_d['compactness']}")


if __name__ == "__main__":
    main()
