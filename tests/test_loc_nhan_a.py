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
