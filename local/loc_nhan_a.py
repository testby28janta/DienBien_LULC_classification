"""Lọc nhãn gợi ý lô rừng 2024 theo hiện trạng trên ảnh mùa khô 2026.

Lô rừng là hiện trạng cuối 2024; đến 2026 có lô cây bụi đã thành rừng, lô rừng đã bị phát, lô nông nghiệp đã lên cây.
Điểm ảnh có nhãn trái với ảnh mùa khô thì bỏ nhãn (về 0), không đổi sang lớp khác: lớp vẫn do mô hình phân từ ảnh.
Ngưỡng đặt theo phân vị trong chính các lô (đo 19/12/2026 trên 535 nghìn điểm ảnh mẫu): rừng có NDVI mùa khô
trung vị 0,76 (p10 0,62), BSI mùa khô -0,23; cây bụi NDVI 0,61, BSI -0,04; nông nghiệp NDVI 0,53, BSI 0,03.
Ngưỡng nông nghiệp siết 20/12/2026 theo 44 đối tượng nông nghiệp trên dốc > 30° mà Claude xem trên ảnh
(`data/samples/mau_B_sua_doc_2026-12-20.geojson`): nương thật NDVI mùa khô trung vị 0,45 (tối đa 0,68), BSI 0,13;
cây bụi và rừng bị gọi nhầm là nông nghiệp NDVI 0,69 đến 0,71, BSI -0,07 đến -0,10. NDVI mùa khô 0,63 tách đúng 86%.

    python local/loc_nhan_a.py --labels nhan_rung_2024.tif --stack dienbien_features_2026_2mua.tif --out nhan_rung_2024_loc.tif
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

log = logging.getLogger("loc_nhan_a")
NEED = ["NDVI_dry", "BSI_dry", "NDVI_med", "slope"]
# chỉ số × 10000 như hợp đồng kênh
T = {"forest_ndvi_dry": 6200, "forest_bsi_dry": -1000,      # rừng còn tán: xanh và không lộ đất mùa khô
     "shrub_min_ndvi_dry": 4500, "shrub_max_ndvi_dry": 7000,  # cây bụi: xanh vừa; dưới là nương đang phát, trên là rừng
     "agri_max_ndvi_dry": 6300, "agri_min_bsi_dry": 0,         # nông nghiệp: mùa khô phải lộ đất hoặc thưa xanh
     # theo từng ngày (mua_kho_theo_ngay.py), chỉnh 20/12/2026 trên 194 mẫu B: nông nghiệp NBR_min trung vị -0,05,
     # NDVI_min 0,27; cây bụi 0,33 và 0,60; rừng 0,40 và 0,65. Ngưỡng dưới giữ 95% nông nghiệp, 6% bụi + rừng.
     "agri_max_nbr_min": 1500, "agri_max_ndvi_min": 4500,    # nông nghiệp 2026: có ngày bị phát, đốt hoặc đất trống
     # Đốt mùa khô rồi tháng 9-11 xanh lại liền với bụi quanh (40 đối tượng xem trên ảnh từng ngày) là nương bỏ hóa,
     # bãi cỏ đốt; nương có trồng thì mùa thu đã gặt (vàng nhạt). Ruộng lúa đất bằng tháng 9 còn xanh nên miễn.
     "wet_green_ndvi_med": 7800, "flat_slope": 800,            # slope lưu độ x 100
     "shrub_min_nbr_min": 500}                                 # bụi bị đốt mà mùa thu không xanh lại: đang canh tác


def keep_mask(lab: np.ndarray, ndvi_dry: np.ndarray, bsi_dry: np.ndarray,
              nbr_min: np.ndarray | None = None, ndvi_min: np.ndarray | None = None,
              ndvi_med: np.ndarray | None = None, slope: np.ndarray | None = None) -> np.ndarray:
    """True nơi nhãn lô còn khớp với ảnh mùa khô 2026 (nhãn 0, 6 và lớp khác giữ nguyên).

    Có nbr_min, ndvi_min (theo từng ngày), ndvi_med (tháng 9-11), slope thì siết thêm nông nghiệp và cây bụi."""
    keep = np.ones(lab.shape, bool)
    f = lab == 4
    keep[f] = (ndvi_dry[f] >= T["forest_ndvi_dry"]) & (bsi_dry[f] < T["forest_bsi_dry"])
    s = lab == 5
    keep[s] = (ndvi_dry[s] >= T["shrub_min_ndvi_dry"]) & (ndvi_dry[s] < T["shrub_max_ndvi_dry"])
    a = lab == 2
    keep[a] = (ndvi_dry[a] < T["agri_max_ndvi_dry"]) | (bsi_dry[a] >= T["agri_min_bsi_dry"])
    if nbr_min is not None:
        regrown = (ndvi_med >= T["wet_green_ndvi_med"]) & (slope >= T["flat_slope"])
        keep[a] &= ((nbr_min[a] < T["agri_max_nbr_min"]) | (ndvi_min[a] < T["agri_max_ndvi_min"])) & ~regrown[a]
        keep[s] &= (nbr_min[s] >= T["shrub_min_nbr_min"]) | regrown[s]
    return keep


def run(labels: Path, stack: Path, out: Path, tile: int = 2048, theo_ngay: Path | None = None) -> dict:
    before, after = np.zeros(8), np.zeros(8)
    with rasterio.open(labels) as L, rasterio.open(stack) as s:
        idx = [list(s.descriptions).index(b) + 1 for b in NEED]
        with rasterio.open(out, "w", **(L.profile | {"compress": "deflate"})) as dst:
            for r0 in range(0, L.height, tile):
                for c0 in range(0, L.width, tile):
                    w = Window(c0, r0, min(tile, L.width - c0), min(tile, L.height - r0))
                    lab = L.read(1, window=w)
                    nd, bs, nmed, sl = s.read(idx, window=w).astype(np.int32)
                    valid = (nd != s.nodata) & (bs != s.nodata)
                    extra = ()
                    if theo_ngay is not None:
                        with rasterio.open(theo_ngay) as t:
                            nb, nm = t.read([list(t.descriptions).index(b) + 1 for b in ("NBR_min", "NDVI_min")], window=w).astype(np.int32)
                        # chỉ nông nghiệp, cây bụi cần ảnh từng ngày; thiếu ảnh tháng 9-11 (nodata âm) thì không coi là xanh lại
                        valid &= ((nb != t.nodata) & (nm != t.nodata)) | ~np.isin(lab, (2, 5))
                        extra = (nb, nm, nmed, sl)
                    k = keep_mask(lab, nd, bs, *extra) & (valid | (lab == 0))   # không có ảnh mùa khô: không kiểm được, bỏ
                    new = np.where(k, lab, 0).astype(lab.dtype)
                    before += np.bincount(lab.ravel(), minlength=8)[:8]
                    after += np.bincount(new.ravel(), minlength=8)[:8]
                    dst.write(new, 1, window=w)
    px_ha = abs(L.transform.a * L.transform.e) / 1e4
    res = {int(c): {"truoc_ha": round(before[c] * px_ha), "sau_ha": round(after[c] * px_ha)} for c in (2, 4, 5, 6) if before[c]}
    log.info("Nhãn trước/sau lọc: %s", res)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--labels", type=Path, required=True)
    ap.add_argument("--stack", type=Path, required=True, help="tệp chồng có kênh mùa khô")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--theo-ngay", type=Path, help="đặc trưng từng ngày mùa khô (mua_kho_theo_ngay.py), siết nông nghiệp và cây bụi")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(run(a.labels, a.stack, a.out, theo_ngay=a.theo_ngay), ensure_ascii=False))


if __name__ == "__main__":
    main()
