"""Áp quyết định của người dùng cho các nhóm chưa chắc chắn (nhom.tif của chua_chac_chan.py) lên bản đồ.

Mỗi nhóm được gán sang một lớp; nhóm không nêu giữ lớp của bản đồ gốc. Lớp 8 = Hỗn giao.

    python local/ap_nhom.py --map lulc_obia_2026.tif --nhom nhom.tif --out ban_do_v8 \
        --gan 3=5,1=5,35=5,55=8,44=8,2=8,45=8,22=8,33=8,37=8,99=8
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import rasterio

HON_GIAO = 8
COLOR_8 = (122, 139, 58, 255)   # khớp make_tiles.PALETTE[8] và docs/index.html


def parse_gan(text: str) -> dict[int, int]:
    """'3=5,55=8' -> {3: 5, 55: 8}; lớp đích phải trong 1..8."""
    out = {}
    for part in filter(None, text.split(",")):
        g, c = (int(v) for v in part.split("="))
        if not 1 <= c <= HON_GIAO or not 1 <= g <= 255:
            raise ValueError(f"cặp nhóm=lớp không hợp lệ: {part}")
        out[g] = c
    return out


def apply(cls: np.ndarray, grp: np.ndarray, gan: dict[int, int]) -> np.ndarray:
    """Lớp mới: theo bảng gán ở nơi có nhóm, còn lại giữ lớp gốc (0 = ngoài vùng giữ 0)."""
    lut = np.zeros(256, np.uint8)
    for g, c in gan.items():
        lut[g] = c
    new = lut[grp]
    return np.where((new > 0) & (cls > 0), new, cls)


def run(map_: Path, nhom: Path, out: Path, gan: dict[int, int]) -> np.ndarray:
    out.mkdir(parents=True, exist_ok=True)
    area = np.zeros(HON_GIAO + 1)
    with rasterio.open(map_) as m, rasterio.open(nhom) as g:
        if (m.shape, m.transform, m.crs) != (g.shape, g.transform, g.crs):
            raise ValueError("bản đồ và nhom.tif không cùng lưới")
        px_ha = abs(m.transform.a * m.transform.e) / 1e4
        with rasterio.open(out / "lulc_obia_2026.tif", "w", **(m.profile | {"compress": "deflate"})) as dst:
            for _, w in m.block_windows(1):
                new = apply(m.read(1, window=w), g.read(1, window=w), gan)
                area += np.bincount(new.ravel(), minlength=HON_GIAO + 1)[:HON_GIAO + 1] * px_ha
                dst.write(new[None], window=w)
            dst.write_colormap(1, m.colormap(1) | {HON_GIAO: COLOR_8})
    (out / "area_by_class.csv").write_text(
        "class,area_ha\n" + "".join(f"{c},{area[c]:.2f}\n" for c in range(1, HON_GIAO + 1)), encoding="utf-8")
    return area


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", type=Path, required=True)
    ap.add_argument("--nhom", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gan", required=True, help="nhóm=lớp, cách nhau bằng dấu phẩy")
    a = ap.parse_args()
    area = run(a.map, a.nhom, a.out, parse_gan(a.gan))
    print("\n".join(f"lớp {c}: {area[c]:,.0f} ha" for c in range(1, HON_GIAO + 1)))
