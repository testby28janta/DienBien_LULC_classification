"""Tách phần bản đồ chưa chắc chắn thành lớp 8 và chia nhóm để người dùng quyết định.

Nhóm theo thứ tự ưu tiên:
  1  Đốt mùa khô 2026, tháng 9-11 xanh lại, dốc >= 8° (lớp 2 hoặc 5): ngô gặt sớm hay nương bỏ hóa, cỏ đốt.
  2  Cây công nghiệp trên dốc > 25° hoặc cao > 1.200 m: vườn khép tán hay rừng.
  3  Cây bụi-cỏ xanh quanh năm (NDVI mùa khô >= 0,64 và tháng 9-11 >= 0,82): rừng thưa, tái sinh hay cây bụi.
     Ngưỡng chọn trên mẫu C2 (bắt 55% điểm rừng bị gọi bụi, 10% điểm bụi thật), nên OA phần "chắc" tính
     trên C2 sẽ lạc quan.
  10+ Chênh xác suất hai lớp đầu của mô hình < ngưỡng: theo cặp lớp (nhỏ hơn MIN_HA gộp vào nhóm "khác").
Ra: lulc_tach.tif (1-7 như cũ, 8 = chưa chắc chắn), nhom.tif (mã nhóm), nhom.csv (diện tích theo nhóm và
lớp hiện tại), nhom.json (tên nhóm).

    python local/chua_chac_chan.py --map runs/v7/lulc_obia_2026.tif --tin-cay runs/v7/tin_cay.tif \
        --stack D:/dienbien/dienbien_features_2026_2mua.tif --theo-ngay D:/dienbien/mua_kho_theo_ngay.tif --out runs/v7_tach
"""
import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

NAMES = {1: "Đô thị", 2: "Nông nghiệp", 3: "Cây công nghiệp", 4: "Rừng", 5: "Cây bụi-cỏ", 6: "Mặt nước", 7: "Đất khác"}
T = {"nbr_burn": 1500, "ndvi_wet_green": 7800, "slope_hill": 800, "slope_steep": 2500, "elev_high": 1200,  # x10000, độ x100, m
     "shrub_green_dry": 6400, "shrub_green_wet": 8200}
TILE = 2048
MIN_HA = 500
OTHER = 99


def pair_code(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Mã nhóm cặp lớp không thứ tự: 10 + 10*min + max (vd Rừng/Cây bụi = 55)."""
    return (10 + 10 * np.minimum(a, b) + np.maximum(a, b)).astype(np.uint8)


def groups(cls, second, margin, nbr_min, ndvi_med, slope, elev, thr, ndvi_dry):
    """Mã nhóm từng điểm ảnh (0 = chắc chắn). Đầu vào nodata là số âm lớn, không lọt điều kiện."""
    g = np.zeros(cls.shape, np.uint8)
    low = (margin < thr) & (cls > 0) & (second > 0) & (second != cls)
    g[low] = pair_code(cls[low], second[low])
    g[(cls == 5) & (ndvi_dry >= T["shrub_green_dry"]) & (ndvi_med >= T["shrub_green_wet"])] = 3
    steep_cn = (cls == 3) & ((slope > T["slope_steep"]) | (elev > T["elev_high"]))
    g[steep_cn] = 2
    burned = np.isin(cls, (2, 5)) & (nbr_min > -32768) & (nbr_min < T["nbr_burn"]) & \
        (ndvi_med >= T["ndvi_wet_green"]) & (slope >= T["slope_hill"])
    g[burned] = 1
    return g


def label(code: int) -> str:
    if code == 1:
        return "Đốt mùa khô, tháng 9-11 xanh lại, đất dốc: nông nghiệp (ngô gặt sớm) hay cây bụi-cỏ (bỏ hóa, cỏ đốt)"
    if code == 2:
        return "Cây công nghiệp trên dốc > 25° hoặc cao > 1.200 m: vườn khép tán hay rừng"
    if code == 3:
        return "Cây bụi-cỏ xanh quanh năm: rừng thưa, rừng tái sinh hay cây bụi"
    if code == OTHER:
        return "Các cặp lớp khác, mô hình phân vân"
    a, b = divmod(code - 10, 10)
    return f"Mô hình phân vân giữa {NAMES[a]} và {NAMES[b]}"


def run(map_: Path, tin_cay: Path, stack: Path, theo_ngay: Path, out: Path, thr: int = 20) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    with rasterio.open(map_) as m, rasterio.open(tin_cay) as tc, rasterio.open(stack) as st, rasterio.open(theo_ngay) as tn:
        sn, tnn = list(st.descriptions), list(tn.descriptions)
        prof = m.profile | {"compress": "deflate"}
        cmap = m.colormap(1) | {8: (230, 0, 200, 255)}
        cnt = np.zeros((256, 8), np.int64)                   # nhóm x lớp hiện tại
        with rasterio.open(out / "nhom.tif", "w", **prof) as dg, rasterio.open(out / "lulc_tach.tif", "w", **prof) as dm:
            for r0 in range(0, m.height, TILE):
                for c0 in range(0, m.width, TILE):
                    w = Window(c0, r0, min(TILE, m.width - c0), min(TILE, m.height - r0))
                    cls = m.read(1, window=w)
                    second, margin = tc.read(window=w)
                    ndvi_med, slope, elev, ndvi_dry = st.read([sn.index(b) + 1 for b in ("NDVI_med", "slope", "elev", "NDVI_dry")], window=w).astype(np.int32)
                    nbr_min = tn.read(tnn.index("NBR_min") + 1, window=w).astype(np.int32)
                    g = groups(cls, second, margin, nbr_min, ndvi_med, slope, elev, thr, ndvi_dry)
                    k = cls > 0
                    cnt += np.bincount(g[k].astype(np.int64) * 8 + cls[k], minlength=256 * 8).reshape(256, 8)
                    dg.write(g[None], window=w)
                    dm.write(np.where(g > 0, 8, cls).astype(np.uint8)[None], window=w)
            dm.write_colormap(1, cmap)
        px_ha = abs(m.transform.a * m.transform.e) / 1e4
    ha = cnt * px_ha
    small = [c for c in range(10, 99) if 0 < ha[c].sum() < MIN_HA]
    # gộp cặp nhỏ: ghi lại nhom.tif
    if small:
        lut = np.arange(256, dtype=np.uint8)
        lut[small] = OTHER
        with rasterio.open(out / "nhom.tif", "r+") as dg:
            for _, w in dg.block_windows(1):
                dg.write(lut[dg.read(1, window=w)][None], window=w)
        for c in small:
            ha[OTHER] += ha[c]
            ha[c] = 0
    rows, meta = [], {}
    for c in [1, 2, 3] + [pair_code(np.array(a), np.array(b)).item() for a, b in combinations(range(1, 8), 2)] + [OTHER]:
        if ha[c].sum() <= 0:
            continue
        meta[c] = label(c)
        rows.append([c, label(c), round(ha[c].sum())] + [round(ha[c][k]) for k in range(1, 8)])
    rows.sort(key=lambda r: -r[2])
    header = ["ma_nhom", "nhom", "dien_tich_ha"] + [f"hien_la_{NAMES[k]}" for k in range(1, 8)]
    (out / "nhom.csv").write_text(",".join(header) + "\n" + "".join(",".join(f'"{v}"' if isinstance(v, str) else str(v) for v in r) + "\n" for r in rows), encoding="utf-8-sig")
    (out / "nhom.json").write_text(json.dumps({"nguong_chenh_xac_suat": thr / 100, "nhom": meta}, ensure_ascii=False, indent=1), encoding="utf-8")
    sure = {NAMES[k]: round(ha[0][k]) for k in range(1, 8)}
    return {"chac_chan_ha": sure, "chua_chac_ha": round(ha[1:].sum()), "nhom": {r[1]: r[2] for r in rows}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k in ("--map", "--tin-cay", "--stack", "--theo-ngay", "--out"):
        ap.add_argument(k, type=Path, required=True)
    ap.add_argument("--nguong", type=int, default=20, help="chênh xác suất hai lớp đầu x100 dưới mức này là chưa chắc")
    a = ap.parse_args()
    print(json.dumps(run(a.map, a.tin_cay, a.stack, a.theo_ngay, a.out, a.nguong), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
