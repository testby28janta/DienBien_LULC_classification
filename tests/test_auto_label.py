import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from auto_label import pixel_flags, rule_class  # noqa: E402


def test_pixel_flags_basic_covers():
    # cột: nhà (NDVI thấp, VV sáng), nước, rừng, đất trống
    b = {"NDVI_med": np.array([1000, 300, 8000, 1500]), "NDVI_dry": np.array([1200, 200, 7000, 1000]),
         "BSI_med": np.array([800, -2000, -3000, 1500]), "BSI_dry": np.array([900, -2000, -2500, 1800]),
         "VV_asc_med": np.array([-300, -2200, -800, -1200]), "VV_ascdry_med": np.array([-400, -2100, -900, -1100]),
         "slope": np.array([300, 0, 2500, 500])}
    f = pixel_flags(b)
    assert f["imp"].tolist() == [True, False, False, False]
    assert f["water"].tolist() == [False, True, False, False]
    assert f["green"].tolist() == [False, False, True, False]
    assert f["bare"].tolist() == [False, False, False, True]


def test_rule_class_thresholds():
    f = {"imp": np.array([0.7, 0.4, 0.4, 0.15, 0.0, 0.0, 0.0, 0.0]),
         "water": np.array([0, 0, 0, 0, 0.9, 0, 0, 0.0]),
         "green": np.array([0, 0, 0, 0, 0, 0.9, 0.9, 0.0]),
         "bare": np.array([0, 0, 0, 0, 0, 0, 0, 0.9])}
    ctx = np.array([0.5, 0.2, 0.01, 0.2, 0, 0.4, 0.05, 0])
    agri = np.zeros(8, bool)
    assert rule_class(f, ctx, agri).tolist() == [1, 2, 0, 0, 5, 6, 0, 7]
    agri[7] = True                                   # đất trống trên đất nông nghiệp: không lấy (có thể là ruộng bỏ hóa)
    assert rule_class(f, ctx, agri)[7] == 0
    f["bare"][7], agri[7] = 0.5, False               # dưới 60% đất trống: không chắc
    assert rule_class(f, ctx, agri)[7] == 0
