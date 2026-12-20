"""Kiểm thử build_stack.py trên ảnh giả có đáp số biết trước."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from build_stack import NAMES, DRY_NAMES, NODATA, run  # noqa: E402

X0, Y0, W, H = 500000.0, 2380000.0, 80, 60      # lưới 10 m ở UTM 48N, quanh 105°E 21,5°N
TR = from_origin(X0, Y0, 10, 10)
S2_ALL = ["B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B09", "B11", "B12", "SCL"]


def write(path, arr, names, dtype, nodata=0):
    with rasterio.open(path, "w", driver="GTiff", width=W, height=H, count=len(names), dtype=dtype,
                       crs="EPSG:32648", transform=TR, nodata=nodata) as d:
        d.write(arr.astype(dtype))
        for i, n in enumerate(names, 1):
            d.set_band_description(i, n)


@pytest.fixture
def scene(tmp_path):
    (tmp_path / "s2").mkdir(); (tmp_path / "asc").mkdir(); (tmp_path / "desc").mkdir()
    for k, red in enumerate((1500, 1700, 1600)):      # phản xạ đỏ 0,05 / 0,07 / 0,06; NIR luôn 0,40
        a = np.full((13, H, W), 2000, "uint16")
        a[S2_ALL.index("B04")] = red
        a[S2_ALL.index("B08")] = 5000
        a[12] = 4                                     # SCL thực vật
        if k == 1:
            a[12, :, :40] = 9                         # cảnh 2 có mây dày ở nửa trái
        write(tmp_path / "s2" / f"s2_{k}.tif", a, S2_ALL, "uint16")
    for d, vals in (("asc", (0.01, 0.02, 0.04)), ("desc", (0.05, 0.05, 0.05))):
        for k, v in enumerate(vals):
            write(tmp_path / d / f"{d}_{k}.tif", np.stack([np.full((H, W), v * 4), np.full((H, W), v)]),
                  ["vv", "vh"], "float32")
    xx = np.arange(W) * 10.0
    write(tmp_path / "dem.tif", np.broadcast_to(500 + 0.1 * xx, (1, H, W)), ["elev"], "float32", nodata=-9999)
    lon, lat = transform("EPSG:32648", "EPSG:4326", [X0 + 100, X0 + 700, X0 + 700, X0 + 100, X0 + 100],
                         [Y0 - 100, Y0 - 100, Y0 - 500, Y0 - 500, Y0 - 100])
    aoi = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {},
           "geometry": {"type": "Polygon", "coordinates": [list(zip(lon, lat))]}}]}
    (tmp_path / "aoi.geojson").write_text(json.dumps(aoi), encoding="utf-8")
    return tmp_path


def test_stack_values_and_contract(scene):
    t = scene
    out = t / "stack.tif"
    stats = run(sorted((t / "s2").glob("*.tif")), sorted((t / "asc").glob("*.tif")),
                sorted((t / "desc").glob("*.tif")), t / "dem.tif", t / "aoi.geojson", out, tile=32)
    with rasterio.open(out) as r:
        assert list(r.descriptions) == NAMES and r.count == 34 and r.res == (10, 10)
        a = r.read()
        b = {n: a[i] for i, n in enumerate(NAMES)}
    inside = b["S2_n"] != NODATA
    assert inside.sum() == stats["pixels_in_aoi"] > 0
    c = (slice(15, 25), slice(15, 25))                  # giữa vùng, nửa trái (cảnh 2 bị mây)
    assert (b["S2_n"][c] == 2).all()
    assert (b["B04_med"][c] == 550).all()               # trung vị của 0,05 và 0,06 (0,07 bị che)
    assert np.allclose(b["NDVI_med"][c], 10000 * (0.4 - 0.055) / (0.4 + 0.055), atol=1)
    assert np.allclose(b["VH_asc_med"][c], 100 * 10 * np.log10(0.02), atol=1)
    assert np.allclose(b["VHVV_asc_med"][c], 100 * 10 * np.log10(0.25), atol=1)
    assert np.allclose(b["slope"][c], 100 * np.degrees(np.arctan(0.1)), atol=2)    # 0,1 m mỗi mét
    assert np.allclose(b["eastness"][c], -10000, atol=5)                           # dốc lên phía đông, sườn quay tây
    assert (a[:, ~inside] == NODATA).all()
    assert stats["pixels_all_bands_valid"] == stats["pixels_in_aoi"]


def test_image_first_then_dem_resumes(scene):
    t = scene
    args = (sorted((t / "s2").glob("*.tif")), sorted((t / "asc").glob("*.tif")), sorted((t / "desc").glob("*.tif")))
    out = t / "stack2.tif"
    assert run(*args, None, t / "aoi.geojson", out, tile=32) is None and not out.exists()
    tiles = sorted((t / "stack2_tiles").glob("*_img.tif"))
    mtimes = [p.stat().st_mtime_ns for p in tiles]
    stats = run(*args, t / "dem.tif", t / "aoi.geojson", out, tile=32)
    assert [p.stat().st_mtime_ns for p in tiles] == mtimes        # ô ảnh đã xong không tính lại
    assert stats["pixels_all_bands_valid"] == stats["pixels_in_aoi"] > 0


def test_dry_season_bands_appended(scene):
    t = scene
    g = lambda d: sorted((t / d).glob("*.tif"))  # noqa: E731
    out = t / "stack3.tif"
    stats = run(g("s2"), g("asc"), g("desc"), t / "dem.tif", t / "aoi.geojson", out, tile=32,
                s2_dry=g("s2"), s1_asc_dry=g("asc"))      # cùng cảnh: kênh mùa khô phải bằng kênh gốc
    with rasterio.open(out) as r:
        assert list(r.descriptions) == NAMES + DRY_NAMES
        a = r.read()
    b = {n: a[i] for i, n in enumerate(NAMES + DRY_NAMES)}
    for x, y in [("B04_med", "B04_dry"), ("NDVI_med", "NDVI_dry"), ("S2_n", "S2_n_dry"), ("VH_asc_p10", "VH_ascdry_p10")]:
        assert (b[x] == b[y]).all()
    assert stats["pixels_all_bands_valid"] == stats["pixels_in_aoi"] > 0
