"""Tải dữ liệu rừng tỉnh Điện Biên từ Hệ thống chia sẻ thông tin ngành Lâm nghiệp (tnr.vnforest.gov.vn).

Nguồn: cổng WFS của trang bản đồ tài nguyên rừng (https://tnr.vnforest.gov.vn/forest-resources/map):
- lô rừng 2024 `F4_DBR_2024:dienbien` (khoảng 225.652 lô, đủ thuộc tính kiểm kê);
- ranh tỉnh và 45 xã, phường sau sáp nhập 2025 (`rg_vn_2025:rg_vn_tinh`, `rg_vn_2025:rg_vn_xa`, matinh = 13).
Cổng trả tối đa 500 đối tượng mỗi lần và bỏ qua startIndex, nên script chia trang theo khoảng mã `id`.
Chạy lại được: các khối đã tải được giữ trong thư mục tạm và bỏ qua.

    python local/tai_du_lieu_rung.py --out D:/dienbien/rung_2024

Dữ liệu thuộc Cục Lâm nghiệp và Kiểm lâm; dùng cho nghiên cứu, ghi nguồn, không đăng lại toàn bộ khi chưa được phép.
"""
from __future__ import annotations

import argparse
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger("tai_du_lieu_rung")
WFS = "https://tnr.vnforest.gov.vn/gs/wfs"
LO_RUNG = "F4_DBR_2024:dienbien"
MATINH_2025 = 13
PAGE = 500                      # giới hạn của cổng: xin nhiều hơn vẫn chỉ nhận 500
UA = "DienBien_LULC_classification (nghien cuu; github.com/testby28janta/DienBien_LULC_classification)"

# Mã loại đất loại rừng (maldlr) -> lớp của đề tài (7 lớp); 0 = không dùng làm nhãn
#  1-64 rừng tự nhiên, 65-76 rừng trồng: 4 Forest
#  83-86 đất trống có cây gỗ tái sinh (DT2), 87-92 không có cây gỗ tái sinh (DT1: cỏ, lau lách, cây bụi): 5 Shrub-grass
#  93-96 đất có cây nông nghiệp: 2 Agriculture (có thể lẫn cây công nghiệp; bộ lọc nhãn theo ảnh loại bớt); 97 mặt nước: 6 Water
#  77-82 đã trồng chưa thành rừng, 98 khác: 0 (mơ hồ). Lớp 1, 7 không có nhãn gợi ý.
#  Lô có loài cây trồng sldlr = "C.su" (cao su, mã RTG/DTR) -> 3 Industrial crops, vì cao su là cây công nghiệp.
def lop_goi_y(maldlr: int | None, sldlr: str | None = None) -> int:
    """Lớp 1..7 của đề tài suy từ maldlr (và loài cây trồng sldlr), hoặc 0 nếu không đủ rõ để làm nhãn."""
    if sldlr == "C.su":
        return 3
    if maldlr is None:
        return 0
    m = int(maldlr)
    return 4 if 1 <= m <= 76 else 5 if 83 <= m <= 92 else 2 if 93 <= m <= 96 else 6 if m == 97 else 0


def get(params: dict, retries: int = 4, timeout: int = 180) -> dict:
    """Một yêu cầu GetFeature, thử lại có giãn cách khi lỗi mạng hoặc lỗi máy chủ."""
    q = {"service": "WFS", "request": "GetFeature", "outputFormat": "application/json", "srsName": "EPSG:4326", **params}
    url = WFS + "?" + urllib.parse.urlencode(q)
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            wait = 5 * 2 ** k
            log.warning("Lỗi %s, thử lại sau %d s", e, wait)
            time.sleep(wait)
    raise RuntimeError(f"Không tải được sau {retries} lần: {url}")


def save_fc(path: Path, feats: list[dict]) -> None:
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")


def tai_ranh(out: Path) -> None:
    """Ranh tỉnh và 45 xã, phường 2025 (nhỏ, một lần gọi mỗi lớp)."""
    for name, layer in (("ranh_tinh_dienbien_2025.geojson", "rg_vn_2025:rg_vn_tinh"),
                        ("ranh_xa_dienbien_2025.geojson", "rg_vn_2025:rg_vn_xa")):
        j = get({"typeName": layer, "maxFeatures": PAGE, "cql_filter": f"matinh={MATINH_2025}"})
        save_fc(out / name, j["features"])
        log.info("%s: %d đối tượng", name, len(j["features"]))
    n_xa = len(json.loads((out / "ranh_xa_dienbien_2025.geojson").read_text(encoding="utf-8"))["features"])
    if n_xa != 45:
        log.warning("Nhận %d xã, phường, khác 45 theo Nghị quyết 1661/NQ-UBTVQH15: kiểm tra lại", n_xa)


def tai_lo_rung(out: Path, delay: float, id_from: int = 1, id_to: int | None = None) -> Path:
    """Tải lô rừng theo khoảng id 500, ghi từng khối, rồi gộp thành GeoJSONSeq (mỗi dòng một lô)."""
    cache = out / "_khoi_lo_rung"
    cache.mkdir(exist_ok=True)
    total = get({"typeName": LO_RUNG, "maxFeatures": 1})["totalFeatures"]
    log.info("Máy chủ báo %d lô rừng", total)
    got, empty, start = 0, 0, id_from
    while (id_to is None or start <= id_to) and got < total and empty < 40:   # 40 khối rỗng liên tiếp = hết dải id
        f = cache / f"id_{start:07d}.geojson"
        if f.exists():
            n = len(json.loads(f.read_text(encoding="utf-8"))["features"])
        else:
            j = get({"typeName": LO_RUNG, "maxFeatures": PAGE, "cql_filter": f"id >= {start} AND id < {start + PAGE}"})
            if len(j["features"]) == PAGE and j.get("totalFeatures", PAGE) > PAGE:
                raise RuntimeError(f"Khối id {start} có hơn {PAGE} lô (id trùng?): giảm PAGE")
            save_fc(f, j["features"])
            n = len(j["features"])
            time.sleep(delay)
        got += n
        empty = 0 if n else empty + 1
        start += PAGE
        if (start // PAGE) % 20 == 0:
            log.info("Đã có %d / %d lô (id < %d)", got, total, start)

    merged = out / "lo_rung_dienbien_2024.geojsonl"
    seen, rows = set(), 0
    with merged.open("w", encoding="utf-8") as w:
        for f in sorted(cache.glob("id_*.geojson")):
            for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
                pid = ft["properties"].get("id")
                if pid in seen:
                    continue
                seen.add(pid)
                ft["properties"]["lop_goi_y"] = lop_goi_y(ft["properties"].get("maldlr"), ft["properties"].get("sldlr"))
                w.write(json.dumps(ft, ensure_ascii=False) + "\n")
                rows += 1
    log.info("Gộp %d lô vào %s (máy chủ báo %d)", rows, merged.name, total)
    if id_to is None and rows != total:
        log.warning("Số lô gộp khác số máy chủ báo: chạy lại để tải bù các khối lỗi")
    return merged


def nhan_raster(lo: Path, luoi: Path, out: Path) -> dict:
    """Raster hóa lop_goi_y của các lô (geojsonl hoặc .gz, EPSG:4326) lên lưới tệp chồng; 0 = không nhãn."""
    import gzip
    import numpy as np
    import rasterio
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom
    with rasterio.open(luoi) as g:
        crs, tr, shape = g.crs, g.transform, (g.height, g.width)
    op = gzip.open if lo.suffix == ".gz" else open
    arr = np.zeros(shape, np.uint8)
    shapes, n, no_geom = [], 0, 0

    def flush() -> None:      # theo đợt, để không giữ 225 nghìn hình học trong RAM
        if shapes:
            rasterize(shapes, out=arr, transform=tr)
            shapes.clear()

    with op(lo, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                ft = json.loads(line)
                c = lop_goi_y(ft["properties"].get("maldlr"), ft["properties"].get("sldlr"))
                if not ft.get("geometry"):
                    no_geom += 1
                elif c:
                    shapes.append((transform_geom("EPSG:4326", crs, ft["geometry"]), c))
                    n += 1
                    if len(shapes) >= 5000:
                        flush()
    flush()
    log.info("%d lô có nhãn gợi ý; %d lô không có hình học, bỏ qua", n, no_geom)
    with rasterio.open(out, "w", driver="GTiff", height=shape[0], width=shape[1], count=1, dtype="uint8", crs=crs,
                       transform=tr, nodata=0, compress="deflate", tiled=True, blockxsize=512, blockysize=512) as d:
        d.write(arr, 1)
    px_ha = abs(tr.a * tr.e) / 1e4
    return {int(c): round(float(n * px_ha), 1) for c, n in enumerate(np.bincount(arr.ravel(), minlength=8)) if c}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--delay", type=float, default=1.0, help="giây nghỉ giữa hai lần gọi, để không làm nặng máy chủ")
    ap.add_argument("--chi-ranh", action="store_true", help="chỉ tải ranh tỉnh và xã")
    ap.add_argument("--id-to", type=int, help="dừng ở id này (để thử)")
    ap.add_argument("--nhan-raster", type=Path, metavar="LO_RUNG", help="không tải; raster hóa lop_goi_y của tệp lô này thành --out (.tif)")
    ap.add_argument("--luoi", type=Path, help="tệp chồng đặc trưng làm lưới cho --nhan-raster")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if a.nhan_raster:
        if not a.luoi:
            ap.error("--nhan-raster cần --luoi")
        print(json.dumps({"dien_tich_ha_theo_lop": nhan_raster(a.nhan_raster, a.luoi, a.out)}))
        return
    a.out.mkdir(parents=True, exist_ok=True)
    tai_ranh(a.out)
    if not a.chi_ranh:
        tai_lo_rung(a.out, a.delay, id_to=a.id_to)


if __name__ == "__main__":
    main()
