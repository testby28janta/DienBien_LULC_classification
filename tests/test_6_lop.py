"""Kiểm mặt nạ mây và NDVI của quy trình 6 lớp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from dac_trung_thoi_gian import S2B, cloud_mask  # noqa: E402
from phan_loai_6_lop import ndvi_b11  # noqa: E402

VEG = dict(zip(S2B, (.03, .05, .03, .1, .35, .2, .1)))


def _scene():
    return {b: np.full((60, 60), v, np.float32) for b, v in VEG.items()}, np.full((60, 60), 4)


def test_roof_kept_cloud_masked():
    ref, scl = _scene()
    for b in S2B:
        ref[b][10:13, 10:13] = .25                      # mái nhà: sáng ở cả hai ngày
    day = {b: v.copy() for b, v in ref.items()}
    for b in S2B:
        day[b][35:50, 35:50] = .4                       # mây: chỉ sáng ở ngày này
    hard, soft = cloud_mask(day, scl, ref)
    assert soft[35:50, 35:50].all() and hard[31, 42] and not hard[11, 11]


def test_ndvi_b11_nodata_and_range():
    a = np.array([[[1, 60]], [[1, 200]], [[1, 20]]], np.uint8)
    n, b = ndvi_b11(a)
    assert np.isnan(n[0, 0]) and np.isnan(b[0, 0]) and .8 < n[0, 1] < 1
