# Kiểm thử OBIA trên ảnh tổng hợp có 4 vùng lớp đã biết. Chạy: python -m pytest -q
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin, xy
from rasterio.warp import transform

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from obia import SEG_BANDS, blk_hash, image_context, object_stats, pick_label, label_counts, run  # noqa: E402

H = W = 320
TR = from_origin(300000, 2440000, 20, 20)
CLS = np.array([[1, 4], [6, 7]])          # bốn góc phần tư


def truth():
    t = np.zeros((H, W), np.uint8)
    for i in range(2):
        for j in range(2):
            t[i * 160:(i + 1) * 160, j * 160:(j + 1) * 160] = CLS[i, j]
    return t


def make_stack(path):
    rng = np.random.default_rng(0)
    t = truth()
    names = SEG_BANDS + ["slope"]
    means = {c: rng.uniform(500, 4000, len(names)) for c in (1, 4, 6, 7)}
    data = np.stack([np.vectorize(lambda c, k=k: means[c][k])(t) for k in range(len(names))])
    data = (data + rng.normal(0, 150, data.shape)).astype("int16")
    data[:, :, :5] = -32768                  # dải nodata ở mép trái
    with rasterio.open(path, "w", driver="GTiff", width=W, height=H, count=len(names), dtype="int16",
                       crs="EPSG:32648", transform=TR, nodata=-32768) as d:
        d.write(data)
        d.descriptions = tuple(names)
    return t


def make_points(path, n=6):
    rng = np.random.default_rng(1)
    t, feats = truth(), []
    for c in (1, 4, 6, 7):
        rr, cc = np.nonzero(t == c)
        k = rng.choice(np.flatnonzero(cc > 20), n, replace=False)
        xs, ys = xy(TR, rr[k], cc[k])
        lon, lat = transform("EPSG:32648", "EPSG:4326", xs, ys)
        feats += [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [a, b]},
                   "properties": {"set": "B", "class": c}} for a, b in zip(lon, lat)]
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")


def check_map(out, t):
    with rasterio.open(out / "lulc_obia_2026.tif") as r, rasterio.open(out / "segments.tif") as s:
        m, seg = r.read(1), s.read(1)
        assert r.transform == TR and m.shape == (H, W)
    assert (m[:, :5] == 0).all() and (seg[:, :5] == 0).all()          # nodata giữ nguyên
    acc = (m[:, 5:] == t[:, 5:]).mean()
    assert acc > 0.95, acc
    return acc


def test_object_stats_matches_numpy():
    rng = np.random.default_rng(2)
    lbl = rng.integers(0, 4, (30, 30))
    data = rng.normal(100, 20, (2, 30, 30))
    st = object_stats(lbl, data, 3)
    for o in (1, 2, 3):
        v = data[1][lbl == o]
        assert np.allclose(st[o, 2:4], [v.mean(), v.std()])


def test_pick_label_purity():
    lbl = np.array([[1, 1, 1, 1, 2, 2, 2, 2]])
    lab = np.array([[4, 4, 4, 6, 7, 0, 0, 0]])
    lb = pick_label(label_counts(lbl, lab, 2), purity=0.7, min_cover=0.0)
    assert lb.tolist() == [0, 4, 7]                  # 3/4 = 0,75 ≥ 0,7
    lb = pick_label(label_counts(lbl, lab, 2), purity=0.8, min_cover=0.5)
    assert lb.tolist() == [0, 0, 0]                  # đối tượng 1 chưa đủ thuần, đối tượng 2 chưa đủ phủ


def test_blk_hash_matches_web_formula():
    assert blk_hash(np.array([300000.0]), np.array([2440000.0]))[0] == (60 * 7919 + 488 * 104729) % 100


def test_obia_with_points_multi_tile(tmp_path):
    t = make_stack(tmp_path / "stack.tif")
    make_points(tmp_path / "b.geojson")
    m = run(tmp_path / "stack.tif", [tmp_path / "b.geojson"], None, tmp_path / "out",
            obj_ha=0.4, tile=128, trees=50)
    check_map(tmp_path / "out", t)
    c = (tmp_path / "out/mau_C_phan_tang.csv").read_text().splitlines()
    assert c[0] == "id,lon,lat,map_class" and len(c) > 100      # 4 lớp có trên bản đồ, mỗi lớp đủ chỗ cho chỉ tiêu
    assert {r.split(",")[3] for r in c[1:]} <= {"1", "4", "6", "7"}
    assert m["n_objects"] > 100 and sum(m["train_by_class"].values()) > 0
    X = np.load(tmp_path / "out/objects.npz")["X"]
    assert X.shape[1] == 3 * 7 + 2 + len(SEG_BANDS) and np.isfinite(X).all()   # mean, std, cha 7 kênh + diện tích, độ thuôn + ngữ cảnh
    area = dict(line.split(",") for line in (tmp_path / "out/area_by_class.csv").read_text().splitlines()[1:])
    assert abs(sum(map(float, area.values())) - H * (W - 5) * 0.04) < 1e-6   # tổng diện tích = vùng hợp lệ


def test_obia_with_auto_labels_only(tmp_path):
    t = make_stack(tmp_path / "stack.tif")
    noisy = t.copy()
    noisy[np.random.default_rng(3).random(t.shape) < 0.1] = 2      # 10% nhãn A sai, lớp không có thật
    with rasterio.open(tmp_path / "a.tif", "w", driver="GTiff", width=W, height=H, count=1, dtype="uint8",
                       crs="EPSG:32648", transform=TR, nodata=0) as d:
        d.write(noisy[None])
    m = run(tmp_path / "stack.tif", [], tmp_path / "a.tif", tmp_path / "out", obj_ha=0.4, tile=128, trees=50)
    check_map(tmp_path / "out", t)
    assert m["train_by_class"][2] == 0               # nhãn nhiễu không qua được ngưỡng độ thuần


def test_ward_is_reference_only(tmp_path):
    # phường giả = nửa trên ảnh: bản đồ vẫn đúng như ảnh, lớp 6 ở nửa dưới chỉ được báo, không bị đổi
    t = make_stack(tmp_path / "stack.tif")
    make_points(tmp_path / "b.geojson")
    (x0, y0), (x1, y1) = xy(TR, 0, 0, offset="ul"), xy(TR, H // 2, W, offset="ul")
    lon, lat = transform("EPSG:32648", "EPSG:4326", [x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0])
    wards = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"xa": "Phường Thử"}, "geometry": {"type": "Polygon", "coordinates": [list(zip(lon, lat))]}}]}
    (tmp_path / "xa.geojson").write_text(json.dumps(wards), encoding="utf-8")
    m = run(tmp_path / "stack.tif", [tmp_path / "b.geojson"], None, tmp_path / "out", obj_ha=0.4, tile=128, trees=50,
            phuong=tmp_path / "xa.geojson")
    check_map(tmp_path / "out", t)
    assert m["urban_green_outside_ward_ha"] > 50          # góc trái dưới (lớp 6) nằm ngoài phường giả


def test_image_context_is_neighbourhood_mean():
    xy = np.array([[0.0, 0.0], [50.0, 50.0], [2000.0, 2000.0]])
    v = np.array([[10.0], [30.0], [100.0]])
    ctx = image_context(xy, np.array([1.0, 3.0, 1.0]), v, radius_m=300)
    assert ctx[0, 0] == ctx[1, 0] == np.float32(25.0) and ctx[2, 0] == 100.0


def test_forest_lot_labels_not_seen_in_image_are_dropped(tmp_path):
    # mô phỏng lô 2024 đã đổi: vài mảng trong vùng lớp 4 bị ghi nhãn 1; ảnh vẫn là lớp 4
    t = make_stack(tmp_path / "stack.tif")
    a = t.copy()
    rng = np.random.default_rng(5)
    for _ in range(12):
        r, c = rng.integers(10, 140), rng.integers(170, 300)
        a[r:r + 14, c:c + 14] = 1
    with rasterio.open(tmp_path / "a.tif", "w", driver="GTiff", width=W, height=H, count=1, dtype="uint8",
                       crs="EPSG:32648", transform=TR, nodata=0) as d:
        d.write(a[None])
    make_points(tmp_path / "b.geojson")
    m = run(tmp_path / "stack.tif", [tmp_path / "b.geojson"], tmp_path / "a.tif", tmp_path / "out",
            obj_ha=0.4, tile=128, trees=50)
    assert m["a_labels_dropped_by_class"][1] >= 1
    check_map(tmp_path / "out", t)


def test_excluded_band_gap_does_not_drop_pixels(tmp_path):
    t = make_stack(tmp_path / "stack.tif")
    with rasterio.open(tmp_path / "stack.tif", "r+") as d:   # kênh phủ thiếu, như S1 đi xuống
        s = d.read(len(SEG_BANDS) + 1)
        s[:100] = -32768
        d.write(s, len(SEG_BANDS) + 1)
    make_points(tmp_path / "b.geojson")
    m = run(tmp_path / "stack.tif", [tmp_path / "b.geojson"], None, tmp_path / "out",
            obj_ha=0.4, tile=128, trees=50, exclude=("slope",))
    check_map(tmp_path / "out", t)
    assert m["params"]["excluded_bands"] == ["slope"]
