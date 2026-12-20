import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from chua_chac_chan import groups, label  # noqa: E402


def test_groups_priority_and_pairs():
    # chắc | phân vân rừng-bụi | cây CN dốc | đốt rồi xanh lại (dù mô hình phân vân) | nodata đốt | ngoài tỉnh
    cls = np.array([4, 4, 3, 2, 5, 0])
    second = np.array([5, 5, 4, 5, 4, 0])
    margin = np.array([60, 10, 60, 5, 60, 0])
    nbr = np.array([3000, 3000, 3000, 500, -32768, 0])
    nmed = np.array([8500, 8500, 8000, 8300, 8300, 0])
    slope = np.array([3000, 3000, 3000, 2000, 2000, 0])
    elev = np.array([900, 900, 600, 900, 900, 0])
    ndry = np.array([7000, 7000, 7000, 5000, 7000, 0])     # điểm 5: bụi xanh quanh năm
    g = groups(cls, second, margin, nbr, nmed, slope, elev, 20, ndry)
    assert g.tolist() == [0, 55, 2, 1, 3, 0]
    assert "Rừng" in label(55) and "Cây bụi-cỏ" in label(55)
