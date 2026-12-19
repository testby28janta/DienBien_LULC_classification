"""dVH = VH tháng 2 (rụng lá cao su) trừ VH tháng 5 (đã ra lá), dB×100, trên lưới tệp chồng; thêm VH tháng 1."""
import glob, numpy as np, rasterio
from rasterio.windows import from_bounds
ST = '/home/claude/data/stack/dienbien_features_2026_2mua.tif'
F = sorted(glob.glob('/home/claude/data/kvnc_janmay/s1_asc/*.tif'))
grp = {'jan': [f for f in F if '/202601' in f], 'feb': [f for f in F if '/202602' in f], 'may': [f for f in F if '/202605' in f]}
src = {f: rasterio.open(f) for f in F}
with rasterio.open(ST) as s: prof, H, W, T = s.profile, s.height, s.width, s.transform
prof.update(count=3, dtype='int16', nodata=-32768, compress='deflate', tiled=True, blockxsize=512, blockysize=512, BIGTIFF='YES')
prof.pop('photometric', None)
with rasterio.open('/home/claude/data/stack/s1_vh_mua_kho.tif', 'w', **prof) as d:
    d.descriptions = ('VH_jan', 'VH_feb', 'dVH_feb_may')
    for r0 in range(0, H, 512):
        h = min(512, H - r0); win = rasterio.windows.Window(0, r0, W, h); b = rasterio.windows.bounds(win, T)
        m = {}
        for k, fs in grp.items():
            acc = np.zeros((h, W)); n = np.zeros((h, W))
            for f in fs:
                a = src[f].read(2, window=from_bounds(*b, src[f].transform), boundless=True, fill_value=0, out_shape=(h, W))
                ok = a > 0; acc[ok] += 10 * np.log10(a[ok]); n[ok] += 1
            m[k] = np.where(n > 0, acc / np.maximum(n, 1), np.nan)
        out = np.stack([m['jan'], m['feb'], m['feb'] - m['may']]) * 100
        d.write(np.where(np.isnan(out), -32768, np.round(out)).astype('int16'), window=win)
print('xong')
