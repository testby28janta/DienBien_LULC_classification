# Kiểm thử thước đo chất lượng phân đoạn. Chạy: python -m pytest -q
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from rasterio.transform import xy
from rasterio.warp import transform

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from seg_eval import adjacency, clinton, morans_i, run, weighted_variance  # noqa: E402
from test_obia import TR, make_stack  # noqa: E402


def test_weighted_variance_zero_for_flat_segments():
    lbl = np.repeat(np.array([[1, 2], [3, 4]]), 4, axis=0).repeat(4, axis=1)
    assert weighted_variance(lbl, lbl[None].astype(float) * 10) == pytest.approx(0)


def test_morans_i_sign():
    lbl = np.arange(1, 65).reshape(8, 8)                  # mỗi điểm ảnh một đối tượng
    checker = (np.indices((8, 8)).sum(0) % 2).astype(float)
    gradient = np.indices((8, 8))[1].astype(float)
    assert morans_i(lbl, checker[None]) == pytest.approx(-1.0)
    assert morans_i(lbl, gradient[None]) > 0.5
    assert len(adjacency(lbl)) == 2 * 8 * 7


def test_clinton_perfect_and_oversegmented():
    ref = np.zeros((4, 8), int); ref[:, :] = 1
    assert clinton(np.ones((4, 8), int), ref) == pytest.approx((0, 0, 0))
    halves = np.where(np.arange(8) < 4, 1, 2)[None].repeat(4, 0)
    o, u, d = clinton(halves, ref)                       # một đa giác bị cắt làm đôi
    assert (o, u, d) == pytest.approx((0.5, 0.0, np.sqrt(0.125)))


def test_run_on_synthetic_stack(tmp_path):
    make_stack(tmp_path / "stack.tif")
    feats = []                                           # bốn góc phần tư làm đa giác tham chiếu
    for r0, c0 in [(0, 5), (0, 160), (160, 5), (160, 160)]:
        cs = [(r0, c0), (r0, c0 + 155), (r0 + 159, c0 + 155), (r0 + 159, c0), (r0, c0)]
        xs, ys = xy(TR, [r for r, c in cs], [c for r, c in cs], offset="ul")
        lon, lat = transform("EPSG:32648", "EPSG:4326", xs, ys)
        feats.append({"type": "Feature", "properties": {"set": "B", "class": 1},
                      "geometry": {"type": "Polygon", "coordinates": [list(map(list, zip(lon, lat)))]}})
    (tmp_path / "b.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    s = run(tmp_path / "stack.tif", [tmp_path / "b.geojson"], tmp_path / "out", [0.2, 1.0, 8.0], [0.1], n_windows=3, size=128)
    assert len(s) == 3 and all(np.isfinite(r["GS"]) and np.isfinite(r["D"]) for r in s)
    assert s[0]["n_obj"] > s[1]["n_obj"] > s[2]["n_obj"]          # đối tượng lớn hơn thì ít hơn
    assert s[0]["V"] <= s[2]["V"] and s[0]["over"] >= s[2]["over"]  # phân đoạn mịn: đồng nhất hơn nhưng cắt vụn đa giác hơn
    assert (tmp_path / "out/seg_eval.csv").read_text().startswith("obj_ha,compactness")
