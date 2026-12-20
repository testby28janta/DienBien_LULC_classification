"""Ứng viên Agriculture (nương, ruộng đang canh tác) và Shrub-grass (cây bụi, cỏ) từ đối tượng có nhãn lô và phổ hai mùa khớp."""
import json, numpy as np, rasterio
from rasterio.windows import Window
from rasterio.features import shapes
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping
B = ['NDVI_med', 'NDVI_dry', 'BSI_dry', 'VH_asc_med', 'slope']
n_obj = json.load(open('/home/claude/data/obia_2mua_A/metrics.json'))['n_objects'] + 1
acc = {k: np.zeros(n_obj) for k in B + ['n', 'row', 'col', 'l2', 'l5']}
with rasterio.open('/home/claude/data/stack/dienbien_features_2026_2mua.tif') as s, rasterio.open('/home/claude/data/obia_2mua_A/segments.tif') as g, rasterio.open('/home/claude/data/rung/nhan_rung_2024.tif') as L:
    idx = [list(s.descriptions).index(b) + 1 for b in B]
    for r0 in range(0, s.height, 2048):
        for c0 in range(0, s.width, 2048):
            w = Window(c0, r0, min(2048, s.width - c0), min(2048, s.height - r0))
            seg = g.read(1, window=w).astype(np.int64)
            if not seg.any(): continue
            a = s.read(idx, window=w); ok = (a != s.nodata).all(0) & (seg > 0); ids = seg[ok]
            lab = L.read(1, window=w)[ok]; rr, cc = np.nonzero(ok)
            for k, v in zip(B, a): acc[k] += np.bincount(ids, v[ok].astype(float), minlength=n_obj)
            for k, v in (('n', np.ones(len(ids))), ('row', rr + r0), ('col', cc + c0), ('l2', lab == 2), ('l5', lab == 5)):
                acc[k] += np.bincount(ids, np.asarray(v, float), minlength=n_obj)
    n = np.maximum(acc['n'], 1); m = {k: acc[k] / n for k in acc if k != 'n'}
    big = acc['n'] >= 60
    agri = big & (m['l2'] > 0.8) & (m['NDVI_med'] > 4500) & (m['NDVI_dry'] < 3500) & (m['BSI_dry'] > 0) & (m['slope'] > 800)
    shrub = big & (m['l5'] > 0.8) & (m['NDVI_med'] > 6000) & (m['NDVI_med'] < 8200) & (m['NDVI_dry'] > 4500) & (m['NDVI_dry'] < 7000) & (m['BSI_dry'] < -500)
    rng = np.random.default_rng(3); x, y = rasterio.transform.xy(s.transform, m['row'], m['col'])
    blk = (np.floor(np.asarray(x) / 5000) * 1e4 + np.floor(np.asarray(y) / 5000)).astype(np.int64)
    keep = {}
    for c, sel in ((2, agri), (5, shrub)):
        seen = {}; ch = []
        for i in rng.permutation(np.nonzero(sel)[0]):
            if seen.get(blk[i], 0) < 2: seen[blk[i]] = seen.get(blk[i], 0) + 1; ch.append(i)
            if len(ch) == 90: break
        keep.update({int(i): c for i in ch}); print(c, int(sel.sum()), len(ch))
    feats = []
    for i, c in keep.items():
        r, cc = int(m['row'][i]), int(m['col'][i]); w = Window(cc - 80, r - 80, 160, 160)
        seg = g.read(1, window=w, boundless=True, fill_value=0); mk = seg == i
        geom = max((shape(gm) for gm, v in shapes(seg.astype('int32'), mask=mk, transform=g.window_transform(w)) if v == i), key=lambda p: p.area)
        gj = transform_geom(g.crs, 'EPSG:4326', mapping(shape({'type': 'Polygon', 'coordinates': [geom.simplify(5).exterior.coords]})))
        feats.append({'type': 'Feature', 'geometry': gj, 'properties': {'set': 'B', 'class': c, 'conf': 2, 'interp': 'nhãn lô + phổ hai mùa, Claude duyệt', 'note': f"NDVI_med={m['NDVI_med'][i]:.0f} NDVI_dry={m['NDVI_dry'][i]:.0f} BSI_dry={m['BSI_dry'][i]:.0f}", 'obj_id': i}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open('/home/claude/work/ung_vien_agri_shrub.geojson', 'w'), ensure_ascii=False)
