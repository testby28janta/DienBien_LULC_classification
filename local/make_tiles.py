"""Cắt tiles XYZ từ tệp chồng đặc trưng (hoặc bản đồ phân loại) để đưa lên GitHub Pages.

Ảnh gốc (S2 L2A, S1 RTC từ Kaggle, tệp chồng int16) KHÔNG lên GitHub; chỉ tiles hiển thị 8 bit lên docs/tiles.

Ví dụ (OSGeo4W Shell hoặc môi trường có GDAL >= 3.6):
    python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif ^
        --bands B04_med,B03_med,B02_med --range 0 2500 --name s2_mau_that
    python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif ^
        --bands VV_asc_med,VH_asc_med,VHVV_asc_med --range -2500 0 --name s1_asc
    python local/make_tiles.py --src D:/dienbien/lulc_obia_2026.tif --classmap --name lulc_2026
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform_bounds

log = logging.getLogger("make_tiles")
DOCS = Path(__file__).resolve().parents[1] / "docs"
LAYER_WARN_MB = 150   # một lớp lớn hơn mức này nên giảm mức phóng
SITE_LIMIT_MB = 900   # GitHub Pages giới hạn trang 1 GB; chừa chỗ cho mã và dữ liệu
# Màu lớp, phải khớp PALETTE trong obia.py / retrain.py, docs/index.html và gee/; 0 = không dữ liệu
# 8-10 là lớp rừng con của retrain.py (núi đá, tre nứa và hỗn giao, rừng trồng); bản đồ v8 dùng 8 = Hỗn giao (local/ap_nhom.py)
PALETTE = {1: (192, 38, 45), 2: (242, 226, 102), 3: (224, 138, 30), 4: (46, 125, 50), 5: (163, 207, 110),
           6: (59, 130, 196), 7: (189, 184, 173), 8: (122, 139, 58), 9: (38, 166, 154), 10: (142, 91, 181)}


def stretch_to_byte(arr: np.ndarray, lo: float, hi: float, valid: np.ndarray) -> np.ndarray:
    """Kéo giãn tuyến tính [lo, hi] về 1..255; điểm không hợp lệ = 0 (trong suốt khi cắt tiles).

    Args:
        arr: Mảng giá trị gốc (cùng đơn vị với lo, hi).
        lo: Giá trị ứng với 1.
        hi: Giá trị ứng với 255; phải lớn hơn lo.
        valid: Mặt nạ boolean các điểm có dữ liệu.

    Returns:
        Mảng uint8 cùng kích thước.
    """
    if hi <= lo:
        raise ValueError("hi phải lớn hơn lo")
    out = 1 + (np.clip(arr.astype("float64"), lo, hi) - lo) / (hi - lo) * 254
    return np.where(valid, np.round(out), 0).astype("uint8")


def band_index(src: rasterio.DatasetReader, name: str) -> int:
    """Tìm số thứ tự kênh (1-based) theo mô tả kênh; chấp nhận cả số."""
    if name.isdigit():
        return int(name)
    try:
        return list(src.descriptions).index(name) + 1
    except ValueError as e:
        raise SystemExit(f"Không thấy kênh '{name}'. Các kênh có: {src.descriptions}") from e


def make_byte_raster(src_path: Path, out: Path, bands: list[str] | None, lo: float, hi: float, classmap: bool) -> None:
    """Ghi GeoTIFF 8 bit (RGB kéo giãn, hoặc 1 kênh có bảng màu cho bản đồ phân loại), xử lý theo khối."""
    with rasterio.open(src_path) as src:
        idx = [1] if classmap else [band_index(src, b) for b in bands]
        prof = src.profile | {"driver": "GTiff", "dtype": "uint8", "count": len(idx), "nodata": 0,
                              "compress": "deflate", "tiled": True, "blockxsize": 512, "blockysize": 512}
        prof.pop("photometric", None)
        with rasterio.open(out, "w", **prof) as dst:
            for _, win in src.block_windows(1):
                a = src.read(idx, window=win)
                data = np.ma.masked_array(a, a == src.nodata if src.nodata is not None else False)  # read(masked=True) chậm ~10 lần
                valid = ~np.ma.getmaskarray(data).any(axis=0)
                if classmap:
                    vals = np.where(valid, data[0].filled(0), 0)
                    if vals.max() > 255 or vals.min() < 0:
                        raise SystemExit("Bản đồ phân loại phải là số nguyên 0..255")
                    dst.write(vals.astype("uint8")[None], window=win)
                else:
                    dst.write(np.stack([stretch_to_byte(b.filled(0), lo, hi, valid) for b in data]), window=win)
            if classmap:
                dst.write_colormap(1, {0: (0, 0, 0, 0), **{k: (*v, 255) for k, v in PALETTE.items()}})
        bounds = transform_bounds(src.crs, "EPSG:4326", *src.bounds)
    out.with_suffix(".bounds.json").write_text(json.dumps(bounds), encoding="utf-8")


def gdal2tiles_cmd() -> list[str]:
    """Lệnh gdal2tiles có trên máy (QGIS/OSGeo4W đặt tên khác nhau)."""
    for name in ("gdal2tiles", "gdal2tiles.py", "gdal2tiles.bat"):
        if shutil.which(name):
            return [shutil.which(name)]
    return [sys.executable, "-m", "osgeo_utils.gdal2tiles"]


def folder_mb(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 2**20


def update_layers(docs: Path, entry: dict) -> None:
    """Thêm hoặc thay lớp cùng tên trong docs/layers.json."""
    path = docs / "layers.json"
    layers = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    layers = [l for l in layers if l.get("name") != entry["name"]] + [entry]
    path.write_text(json.dumps(layers, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--name", required=True, help="tên thư mục tiles, chỉ chữ thường, số, gạch dưới")
    ap.add_argument("--bands", help="3 kênh R,G,B theo tên mô tả kênh hoặc số")
    ap.add_argument("--range", nargs=2, type=float, metavar=("LO", "HI"), help="khoảng kéo giãn theo đơn vị lưu trong tệp")
    ap.add_argument("--classmap", action="store_true", help="bản đồ phân loại: nội suy gần nhất, PNG không mất dữ liệu")
    ap.add_argument("--zoom", default="8-13", help="13 ≈ 18 m, 14 ≈ 9 m mỗi điểm ảnh ở vĩ độ Điện Biên; ảnh 10 m nên dùng 8-14 cho vùng đô thị, xem dung lượng báo ra")
    ap.add_argument("--processes", type=int, default=4)
    ap.add_argument("--docs", type=Path, default=DOCS)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if not a.classmap and (not a.bands or len(a.bands.split(",")) != 3 or not a.range):
        ap.error("ảnh màu cần --bands R,G,B và --range LO HI")

    out_dir = a.docs / "tiles" / a.name
    ext = "png" if a.classmap else "webp"   # WebP có lớp alpha và nhỏ; bản đồ phân loại phải không mất dữ liệu
    with tempfile.TemporaryDirectory() as tmp:
        byte_tif = Path(tmp) / f"{a.name}.tif"
        make_byte_raster(a.src, byte_tif, None if a.classmap else a.bands.split(","),
                         *(a.range or (0, 1)), a.classmap)
        bounds = json.loads(byte_tif.with_suffix(".bounds.json").read_text(encoding="utf-8"))
        if a.classmap:   # bảng màu -> RGBA để gdal2tiles giữ đúng màu từng lớp
            rgba = Path(tmp) / f"{a.name}_rgba.vrt"
            subprocess.run(["gdal_translate", "-of", "VRT", "-expand", "rgba", str(byte_tif), str(rgba)], check=True)
            byte_tif = rgba
        cmd = gdal2tiles_cmd() + ["--xyz", "-z", a.zoom, "-r", "near" if a.classmap else "average",
                                  "--tiledriver", ext.upper(), "--processes", str(a.processes), "-w", "none",
                                  str(byte_tif), str(out_dir)]
        log.info("Chạy: %s", " ".join(cmd))
        subprocess.run(cmd, check=True)

    mb, site = folder_mb(out_dir), folder_mb(a.docs)
    log.info("Lớp %s: %.1f MB; toàn trang docs/: %.1f MB", a.name, mb, site)
    if mb > LAYER_WARN_MB:
        log.warning("Lớp lớn hơn %d MB: cân nhắc --zoom 8-12", LAYER_WARN_MB)
    if site > SITE_LIMIT_MB:
        raise SystemExit(f"docs/ đã {site:.0f} MB, vượt ngưỡng an toàn {SITE_LIMIT_MB} MB của GitHub Pages")
    w, s, e, n = bounds
    lo, hi = (int(z) for z in a.zoom.split("-"))
    update_layers(a.docs, {"name": a.name, "url": f"tiles/{a.name}/{{z}}/{{x}}/{{y}}.{ext}", "isMap": a.classmap,
                           "on": False, "minz": lo, "maxz": hi, "bounds": [[s, w], [n, e]]})
    log.info("Đã thêm vào docs/layers.json")


if __name__ == "__main__":
    main()
