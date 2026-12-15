# Chạy: python -m pytest -q
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from olofsson import olofsson  # noqa: E402


def test_perfect_map_keeps_area_and_zero_error():
    m = np.array([1, 1, 1, 2, 2, 2])
    tbl, oa, ci = olofsson(m, m, {1: 70.0, 2: 30.0})
    assert oa == pytest.approx(1.0) and ci == pytest.approx(0.0)
    assert tbl.adj_area_ha.tolist() == pytest.approx([70.0, 30.0])
    assert tbl.ci95_ha.tolist() == pytest.approx([0.0, 0.0])


def test_two_class_hand_computed():
    # W = 0.8, 0.2; tầng 1: 9 đúng, 1 sai; tầng 2: 2 sai, 8 đúng
    m = np.array([1] * 10 + [2] * 10)
    r = np.array([1] * 9 + [2] + [1] * 2 + [2] * 8)
    tbl, oa, _ = olofsson(m, r, {1: 80.0, 2: 20.0})
    assert oa == pytest.approx(0.72 + 0.16)
    assert tbl.adj_area_ha.tolist() == pytest.approx([76.0, 24.0])
    assert tbl.UA.tolist() == pytest.approx([0.9, 0.8])
    assert tbl.PA.tolist() == pytest.approx([0.72 / 0.76, 0.16 / 0.24])


def test_stratum_with_one_sample_raises():
    with pytest.raises(ValueError):
        olofsson(np.array([1, 1, 2]), np.array([1, 1, 2]), {1: 50.0, 2: 50.0})
