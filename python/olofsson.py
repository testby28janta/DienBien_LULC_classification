"""Độ chính xác và diện tích hiệu chỉnh theo Olofsson et al. (2014), RSE 148: 42-57.

Đầu vào: CSV mẫu C xuất từ công cụ web (cột map_class, ref_class) và CSV diện tích bản đồ
theo lớp (cột class, area_ha) xuất từ GEE hoặc tính trên máy.

    python python/olofsson.py data/samples/mau_C.csv runs/2027-01_final/area_by_class.csv
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

Z95 = 1.96


def olofsson(map_cls: np.ndarray, ref_cls: np.ndarray, area_ha: dict[int, float]) -> tuple[pd.DataFrame, float, float]:
    """Ước lượng không chệch cho mẫu ngẫu nhiên phân tầng theo lớp bản đồ.

    Args:
        map_cls: Lớp bản đồ của từng mẫu.
        ref_cls: Nhãn tham chiếu của từng mẫu.
        area_ha: Diện tích bản đồ mỗi lớp (ha); xác định các tầng.

    Returns:
        Bảng theo lớp (diện tích bản đồ, diện tích hiệu chỉnh, CI 95%, UA, PA), OA và CI 95% của OA.

    Raises:
        ValueError: Khi một tầng có ít hơn 2 mẫu hoặc mẫu thuộc lớp không có trong area_ha.
    """
    classes = sorted(area_ha)
    if not set(np.unique(map_cls)) <= set(classes):
        raise ValueError("Có mẫu thuộc lớp bản đồ không có trong bảng diện tích")
    A = np.array([area_ha[c] for c in classes], float)
    W = A / A.sum()
    n = pd.crosstab(pd.Series(map_cls, name="map"), pd.Series(ref_cls, name="ref")) \
        .reindex(index=classes, columns=classes, fill_value=0).to_numpy(float)
    n_i = n.sum(axis=1)
    if (n_i < 2).any():
        raise ValueError(f"Mỗi tầng cần ít nhất 2 mẫu; hiện có {dict(zip(classes, n_i.astype(int)))}")
    frac = n / n_i[:, None]
    p = W[:, None] * frac                                   # ma trận tỷ lệ diện tích
    oa = np.trace(p)
    with np.errstate(invalid="ignore", divide="ignore"):
        ua, pa = np.diag(p) / p.sum(axis=1), np.diag(p) / p.sum(axis=0)
    se_p = np.sqrt((W[:, None] ** 2 * frac * (1 - frac) / (n_i[:, None] - 1)).sum(axis=0))
    se_oa = np.sqrt(np.sum(W ** 2 * ua * (1 - ua) / (n_i - 1)))
    table = pd.DataFrame({"class": classes, "map_area_ha": A, "adj_area_ha": p.sum(axis=0) * A.sum(),
                          "ci95_ha": Z95 * se_p * A.sum(), "UA": ua, "PA": pa})
    return table, float(oa), float(Z95 * se_oa)


if __name__ == "__main__":
    samples = pd.read_csv(sys.argv[1]).dropna(subset=["map_class", "ref_class"])
    areas = pd.read_csv(sys.argv[2])
    tbl, oa, ci = olofsson(samples.map_class.astype(int).to_numpy(), samples.ref_class.astype(int).to_numpy(),
                           dict(zip(areas["class"].astype(int), areas["area_ha"])))
    print(tbl.round(3).to_string(index=False))
    print(f"OA = {oa:.3f} ± {ci:.3f} (CI 95%), n = {len(samples)}")
