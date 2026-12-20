"""Đánh giá bản đồ v4 bằng mẫu C2 (rút phân tầng theo bản đồ obia_final), ước lượng Stehman (2014)."""
import sys
import numpy as np, pandas as pd, rasterio
from pathlib import Path
from pyproj import Transformer
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from olofsson import stehman  # noqa: E402

d = pd.read_csv(sys.argv[1]); old = pd.read_csv(sys.argv[2]); new_map = sys.argv[3]
x, y = Transformer.from_crs(4326, 32648, always_xy=True).transform(d.lon.values, d.lat.values)
with rasterio.open(new_map) as r:
    d["new"] = [v[0] for v in r.sample(zip(x, y))]
tbl, oa, ci = stehman(d.map_class.to_numpy(), d.new.to_numpy(), d.ref_class.to_numpy(),
                      dict(zip(old["class"], old["area_ha"])), list(range(1, 8)))
print(tbl.round(3).to_string(index=False))
print(f"OA = {oa:.3f} ± {ci:.3f} (CI 95%), n = {len(d)}; mẫu đổi lớp so với bản đồ cũ: {(d.new != d.map_class).sum()}")
