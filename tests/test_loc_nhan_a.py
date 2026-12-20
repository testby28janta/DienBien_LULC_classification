import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from loc_nhan_a import keep_mask  # noqa: E402


def test_labels_that_disagree_with_dry_season_are_dropped():
    # rừng còn | rừng bị phát | bụi | bụi đã thành rừng | bụi đang phát nương | nông nghiệp | nông nghiệp như rừng | nước
    # | nông nghiệp đã thành bụi | nông nghiệp xanh nhưng lộ đất
    lab = np.array([4, 4, 5, 5, 5, 2, 2, 6, 2, 2])
    nd = np.array([7800, 3000, 6000, 8000, 3000, 4000, 8000, 500, 6800, 6800])
    bs = np.array([-2500, 800, -500, -2500, 1200, 500, -2500, -3000, -700, 300])
    assert keep_mask(lab, nd, bs).tolist() == [True, False, True, False, False, True, False, True, False, True]


def test_daily_evidence_tightens_agri_and_shrub():
    # nông nghiệp có đốt, mùa thu đã gặt | nông nghiệp xanh suốt mùa khô | bụi còn nguyên | bụi bị đốt rồi canh tác
    # | nông nghiệp đốt nhưng mùa thu xanh lại trên dốc (bỏ hóa) | ruộng đất bằng mùa thu còn xanh | bụi đốt rồi xanh lại
    lab = np.array([2, 2, 5, 5, 2, 2, 5])
    nd = np.array([5000, 5000, 6000, 6000, 5000, 5000, 6000])
    bs = np.array([500, 500, -500, -500, 500, 500, -500])
    nbr_min = np.array([-500, 3000, 3000, 0, -500, -500, 0])
    ndvi_min = np.array([2500, 5500, 5800, 2000, 2500, 2500, 2000])
    ndvi_med = np.array([6500, 6500, 8200, 6500, 8300, 8300, 8300])
    slope = np.array([2000, 2000, 2000, 2000, 2500, 300, 2500])
    assert keep_mask(lab, nd, bs, nbr_min, ndvi_min, ndvi_med, slope).tolist() == [True, False, True, False, False, True, True]
