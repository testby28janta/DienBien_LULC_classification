# Kiểm thử phần gán nhãn của retrain.py. Chạy: python -m pytest -q
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from retrain import fill_missing, forest_subclass, object_tables  # noqa: E402


def test_forest_subclass():
    m = np.array([0, 16, 41, 59, 65, 83, 93])
    assert forest_subclass(m).tolist() == [0, 4, 8, 9, 10, 0, 0]


def test_fill_missing():
    a = np.array([[1.0, 2.0], [np.nan, 4.0], [3.0, 6.0]])
    out = fill_missing(a)
    assert out[1].tolist() == [2.0, 4.0, 1.0] and out[0, 2] == 0


def test_object_tables(tmp_path):
    seg = np.array([[1, 1, 2, 2], [1, 1, 2, 2]], np.int32)
    prof = dict(driver="GTiff", height=2, width=4, crs="EPSG:32648", transform=from_origin(0, 20, 10, 10))
    with rasterio.open(tmp_path / "seg.tif", "w", count=1, dtype="int32", **prof) as d:
        d.write(seg, 1)
    with rasterio.open(tmp_path / "a.tif", "w", count=1, dtype="uint8", **prof) as d:
        d.write(np.array([[4, 4, 2, 2], [4, 4, 2, 0]], np.uint8), 1)
    with rasterio.open(tmp_path / "f.tif", "w", count=1, dtype="uint8", **prof) as d:
        d.write(np.array([[16, 41, 93, 93], [41, 41, 93, 93]], np.uint8), 1)
    with rasterio.open(tmp_path / "x.tif", "w", count=1, dtype="int16", nodata=-32768, **prof) as d:
        d.write(np.array([[10, 20, -32768, 40], [30, 40, 40, 40]], np.int16), 1)
    cb, ca, cf, means, names = object_tables(tmp_path / "seg.tif", 2, np.zeros((2, 4), np.uint8), tmp_path / "a.tif",
                                             tmp_path / "f.tif", [tmp_path / "x.tif"])
    assert ca[1, 4] == 4 and ca[2, 2] == 3
    assert cf[1, 8] == 3 and cf[1, 4] == 1 and cf[2, 1:].sum() == 0
    assert means[:, 0].tolist() == [25.0, 40.0] and len(names) == 1

