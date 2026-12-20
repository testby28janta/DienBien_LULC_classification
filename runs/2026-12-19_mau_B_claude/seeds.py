"""Đối tượng (segments) chứa các điểm cho trước -> đa giác mẫu B, kèm thống kê phổ."""
import json, sys, numpy as np, rasterio
from rasterio.features import shapes
from rasterio.warp import transform as wtrans, transform_geom
from rasterio.windows import Window
from shapely.geometry import shape, mapping
pts, cls, note, out = json.loads(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
feats = []
with rasterio.open('/home/claude/data/obia_2mua_A/segments.tif') as g, rasterio.open('/home/claude/data/stack/dienbien_features_2026_2mua.tif') as s:
    n = list(s.descriptions); ii = [n.index(b) + 1 for b in ['NDVI_med', 'NDVI_dry', 'BSI_dry', 'VH_asc_med', 'slope']]
    xs, ys = wtrans('EPSG:4326', g.crs, [p[1] for p in pts], [p[0] for p in pts])
    for (la, lo), x, y in zip(pts, xs, ys):
        r, c = g.index(x, y); w = Window(c - 60, r - 60, 120, 120)
        seg = g.read(1, window=w); oid = seg[60, 60]
        if oid == 0: continue
        m = seg == oid
        a = s.read(ii, window=w).astype(float)
        st = [round(float(a[k][m].mean()), 0) for k in range(5)]
        geom = max((shape(gm) for gm, v in shapes(seg.astype('int32'), mask=m, transform=g.window_transform(w)) if v == oid), key=lambda p: p.area)
        gj = transform_geom(g.crs, 'EPSG:4326', mapping(shape({'type': 'Polygon', 'coordinates': [geom.simplify(5).exterior.coords]})))
        print(la, lo, int(oid), 'ha=%.2f' % (geom.area / 1e4), 'NDVImed,NDVIdry,BSIdry,VH,slope=', st)
        feats.append({'type': 'Feature', 'geometry': gj, 'properties': {'set': 'B', 'class': cls, 'conf': 2, 'interp': 'Claude', 'note': note, 'obj_id': int(oid)}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(out, 'w'), ensure_ascii=False)
print(len(feats))
