# Kiểm tra bước tạo raster 8 bit và layers.json (không chạy gdal2tiles)
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from make_tiles import make_byte_raster, stretch_to_byte, update_layers  # noqa: E402


def test_stretch_maps_ends_and_nodata():
    a = np.array([[0, 1250, 2500, 9999]])
    v = np.array([[True, True, True, False]])
    assert stretch_to_byte(a, 0, 2500, v).tolist() == [[1, 128, 255, 0]]
    with pytest.raises(ValueError):
        stretch_to_byte(a, 5, 5, v)


def _stack(path, nodata=-32768):
    data = np.arange(3 * 600 * 600, dtype="int16").reshape(3, 600, 600) % 3000
    data[:, 0, 0] = nodata
    prof = dict(driver="GTiff", width=600, height=600, count=3, dtype="int16", crs="EPSG:32648",
                transform=from_origin(300000, 2440000, 20, 20), nodata=nodata)
    with rasterio.open(path, "w", **prof) as d:
        d.write(data)
        d.descriptions = ("B04_med", "B03_med", "B02_med")
    return data


def test_byte_raster_by_band_name(tmp_path):
    src = tmp_path / "stack.tif"
    data = _stack(src)
    out = tmp_path / "rgb.tif"
    make_byte_raster(src, out, ["B04_med", "B03_med", "B02_med"], 0, 2500, classmap=False)
    with rasterio.open(out) as r:
        b = r.read()
    assert b.dtype == np.uint8 and b.shape == (3, 600, 600)
    assert (b[:, 0, 0] == 0).all() and (b[:, 1:, 1:] > 0).all()   # chỉ điểm nodata là 0
    assert b[0, 5, 5] == stretch_to_byte(data[0, 5, 5:6], 0, 2500, np.array([True]))[0]
    s, w = json.loads(out.with_suffix(".bounds.json").read_text())[1::-1]
    assert 21 < s < 23 and 102 < w < 104   # x = 300000 ở múi 48 nằm gần 103°E, trong vùng Điện Biên


def test_classmap_keeps_codes_and_palette(tmp_path):
    src = tmp_path / "cls.tif"
    cls = (np.arange(100 * 100).reshape(1, 100, 100) % 8).astype("uint8")
    with rasterio.open(src, "w", driver="GTiff", width=100, height=100, count=1, dtype="uint8", crs="EPSG:32648",
                       transform=from_origin(300000, 2440000, 20, 20), nodata=0) as d:
        d.write(cls)
    out = tmp_path / "cls8.tif"
    make_byte_raster(src, out, None, 0, 1, classmap=True)
    with rasterio.open(out) as r:
        assert (r.read() == cls).all()
        assert r.colormap(1)[4][:3] == (46, 125, 50)                # rừng và cây bụi


def test_update_layers_replaces_same_name(tmp_path):
    update_layers(tmp_path, {"name": "a", "url": "u1"})
    update_layers(tmp_path, {"name": "a", "url": "u2"})
    assert json.loads((tmp_path / "layers.json").read_text(encoding="utf-8")) == [{"name": "a", "url": "u2"}]
