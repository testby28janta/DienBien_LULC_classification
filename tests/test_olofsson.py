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
    assert tbl.UA_ci95[0] == pytest.approx(1.96 * 0.1)
    # PA lớp 1 tính tay theo công thức 7: V = (80²(4/76)²·0.09/9 + (72/76)²·20²·0.16/9) / 76²
    v = (80 ** 2 * (4 / 76) ** 2 * 0.01 + (72 / 76) ** 2 * 400 * 0.16 / 9) / 76 ** 2
    assert tbl.PA_ci95[0] == pytest.approx(1.96 * v ** 0.5)


def test_class_absent_from_map_still_gets_omitted_area():
    # lớp 9 không có trên bản đồ nhưng 1 mẫu của tầng 1 thực ra là lớp 9: diện tích hiệu chỉnh của 9 > 0
    m = np.array([1] * 10 + [2] * 10)
    r = np.array([1] * 9 + [9] + [2] * 10)
    tbl, oa, ci = olofsson(m, r, {1: 50.0, 2: 50.0, 9: 0.0})
    assert tbl.set_index("class").adj_area_ha[9] == pytest.approx(5.0)
    assert oa == pytest.approx(0.95) and np.isfinite(ci)
    assert np.isnan(tbl.set_index("class").UA[9])


def test_stratum_with_one_sample_raises():
    with pytest.raises(ValueError):
        olofsson(np.array([1, 1, 2]), np.array([1, 1, 2]), {1: 50.0, 2: 50.0})


def test_stehman_equals_olofsson_when_map_unchanged():
    # bản đồ mới trùng bản đồ cũ thì Stehman phải cho cùng OA, UA, PA, diện tích như Olofsson
    from olofsson import olofsson, stehman
    rng = np.random.default_rng(0)
    area = {1: 200.0, 2: 700.0, 3: 100.0}
    m = np.repeat([1, 2, 3], [30, 40, 30])
    r = np.where(rng.random(100) < 0.8, m, rng.integers(1, 4, 100))
    t1, oa1, _ = olofsson(m, r, area)
    t2, oa2, _ = stehman(m, m, r, area, [1, 2, 3])
    assert abs(oa1 - oa2) < 1e-9
    assert np.allclose(t1.UA, t2.UA) and np.allclose(t1.PA, t2.PA) and np.allclose(t1.adj_area_ha, t2.ref_area_ha)
