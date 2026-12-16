/*****************************************************************
 * BẢN ĐỒ LỚP PHỦ SỬ DỤNG ĐẤT TỈNH ĐIỆN BIÊN NĂM 2026
 * Đầu vào: tệp chồng đặc trưng xử lý trên máy từ S2 L1C + S1 GRD + DEM (README, mục "Hợp đồng kênh"),
 * tải lên làm asset. Không dùng sản phẩm L2A.
 * Vai trò: (1) xuất raster nhãn tự động A cho phân loại đối tượng (local/obia.py, mô hình chính);
 * (2) chạy Random Forest theo điểm ảnh làm đường cơ sở để so với OBIA (thí nghiệm E-pixel).
 * Nhãn: A = tự động từ các sản phẩm tham khảo đồng thuận; B = mẫu từ công cụ web (tùy chọn).
 * Lớp: 1 LUA, 2 HNK, 3 CLN, 4 rừng tự nhiên, 5 rừng trồng, 6 cây bụi/cỏ, 7 mặt nước, 8 xây dựng, 9 đất trống
 *****************************************************************/

var FEATURE_ASSET = 'projects/YOUR_PROJECT/assets/dienbien_features_2026';
var SAMPLES_B_ASSET = '';       // vd 'projects/YOUR_PROJECT/assets/mau_B_2026' (GeoJSON từ công cụ web); '' = chỉ dùng A
var YEAR = 2026, SCALE = 20, N_TREES = 200, N_PER_CLASS = 1500, TEST_PCT = 20;
var FOLDER = 'GEE_DienBien_2026', UTM = 'EPSG:32648';
var CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9];
var PALETTE = ['FFFC82', 'FFF0B4', 'FFD2A0', 'AAFF32', 'B4FFB4', 'C8D2A0', 'B4FFFF', 'FFA0FF', 'E6E6C8'];

// ---------- 1. Ranh tỉnh (không đổi sau 2025) và tệp chồng ----------
var province = ee.FeatureCollection('WM/geoLab/geoBoundaries/600/ADM1')
  .filter(ee.Filter.eq('shapeGroup', 'VNM')).filterBounds(ee.Geometry.Point([103.02, 21.39]));
var aoi = province.geometry();
var stack = ee.Image(FEATURE_ASSET).clip(aoi);
var bands = stack.bandNames();
var REQUIRED = ['FLOOD_p90', 'VH_p10', 'slope', 'B4_dry', 'B8_dry'];
print('Kenh thieu so voi hop dong (phai rong)', ee.List(REQUIRED).removeAll(bands));
print('So kenh', bands.size(), 'ngay cuoi du lieu', stack.get('end_date'));

// ---------- 2. Nhãn tự động (A) từ các sản phẩm tham khảo đồng thuận ----------
var start = ee.Date.fromYMD(YEAR, 1, 1), end = ee.Date.fromYMD(YEAR + 1, 1, 1);
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(aoi).filterDate(start, end).select('label').mode();
var wc = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var gfc = ee.Image('JRC/GFC2020_subtypes/V1').select('Map');
function prob(path) {
  var c = ee.ImageCollection(path).filterDate('2023-01-01', '2024-01-01').filterBounds(aoi);
  return ee.Image(ee.Algorithms.If(c.size().gt(0), c.select('probability').mosaic(), ee.Image(0))).unmask(0).rename('p');
}
var treeCrop = prob('projects/forestdatapartnership/assets/coffee/model_2025a')
  .max(prob('projects/forestdatapartnership/assets/rubber/model_2025a')).gt(0.9);
// Hệ số lưu: FLOOD ×10000 (ngưỡng 0 không đổi), dB ×100, độ dốc ×100
var flooded = stack.select('FLOOD_p90').gt(0).or(stack.select('VH_p10').lt(-2100));
var slopeDeg = stack.select('slope').divide(100);
var cropBoth = dw.eq(4).and(wc.eq(40));
var labelA = ee.Image(0)
  .where(cropBoth.and(flooded).and(slopeDeg.lt(20)), 1)
  .where(cropBoth.and(flooded.not()), 2)
  .where(treeCrop.and(dw.eq(1).or(dw.eq(4)).or(dw.eq(5))), 3)
  .where(dw.eq(1).and(wc.eq(10)).and(gfc.eq(1).or(gfc.eq(10))).and(treeCrop.not()), 4)
  .where(dw.eq(1).and(wc.eq(10)).and(gfc.eq(20)).and(treeCrop.not()), 5)
  .where(dw.eq(5).or(dw.eq(2)).and(wc.eq(20).or(wc.eq(30))), 6)
  .where(dw.eq(0).and(wc.eq(80)), 7)
  .where(dw.eq(6).and(wc.eq(50)), 8)
  .where(dw.eq(7).and(wc.eq(60)), 9)
  .selfMask().rename('class').toByte();

// Khối 5 km: cùng công thức băm với công cụ web (docs/index.html)
var blk = ee.Image.pixelCoordinates(ee.Projection(UTM)).divide(5000).floor();
var blkHash = blk.select('x').multiply(7919).add(blk.select('y').multiply(104729)).mod(100).abs().rename('blk_hash');

var ptsA = stack.addBands(blkHash).addBands(labelA).stratifiedSample({
  numPoints: N_PER_CLASS, classBand: 'class', region: aoi, scale: SCALE, projection: UTM,
  seed: 2026, geometries: true, tileScale: 16
}).map(function (f) { return f.set('src', 'A'); });

// ---------- 3. Mẫu B từ công cụ web (đã có class, blk_hash) ----------
var pts = ptsA;
if (SAMPLES_B_ASSET !== '') {
  var ptsB = stack.sampleRegions({
    collection: ee.FeatureCollection(SAMPLES_B_ASSET).filter(ee.Filter.eq('set', 'B')).select(['class', 'blk_hash']),
    properties: ['class', 'blk_hash'], scale: SCALE, projection: UTM, tileScale: 16, geometries: true
  }).map(function (f) { return f.set('src', 'B'); });
  pts = ptsA.merge(ptsB);
  print('Diem anh mau B theo lop', ptsB.aggregate_histogram('class'));
}
var test = pts.filter(ee.Filter.lt('blk_hash', TEST_PCT));
var train = pts.filter(ee.Filter.gte('blk_hash', TEST_PCT));

// ---------- 4. Random Forest ----------
var rf = ee.Classifier.smileRandomForest({numberOfTrees: N_TREES, seed: 42})
  .train({features: train, classProperty: 'class', inputProperties: bands});
var cls = stack.classify(rf).reproject(UTM, null, SCALE).toByte();   // cố định lưới 20 m trước phép lân cận
var mapped = cls.where(cls.connectedPixelCount(32, true).lt(12), cls.focalMode(1.5, 'square', 'pixels'))
  .clip(aoi).rename('class').toByte();

Map.centerObject(aoi, 9);
Map.addLayer(labelA, {min: 1, max: 9, palette: PALETTE}, 'Nhan tu dong A', false);
Map.addLayer(mapped, {min: 1, max: 9, palette: PALETTE}, 'LULC 2026');

// ---------- 5. Kiểm tra trên khối độc lập (mức khớp với nhãn A/B, chưa phải độ chính xác thực) ----------
var cm = test.classify(rf).errorMatrix('class', 'classification', CLASSES);
var area = ee.Image.pixelArea().divide(1e4).addBands(mapped).reduceRegion({
  reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
  geometry: aoi, scale: SCALE, crs: UTM, maxPixels: 1e13, tileScale: 16});
var metrics = ee.Feature(null, {
  OA: cm.accuracy(), F1: cm.fscore(), UA: cm.consumersAccuracy().project([1]).toList(),
  PA: cm.producersAccuracy().toList().flatten(), matrix: cm.array().toList(),
  n_train: train.size(), n_test: test.size(), n_train_by_class: train.aggregate_histogram('class'),
  importance: rf.explain().get('importance'), area_ha_by_class: area.get('groups'),
  feature_asset: FEATURE_ASSET, samples_b_asset: SAMPLES_B_ASSET, n_trees: N_TREES, seed: 42
});

// ---------- 6. Xuất ----------
Export.table.toDrive({collection: ee.FeatureCollection([metrics]), description: 'DB2026_metrics', folder: FOLDER, fileFormat: 'GeoJSON'});
Export.image.toDrive({image: mapped, description: 'DB2026_LULC_20m', folder: FOLDER, region: aoi,
  scale: SCALE, crs: UTM, maxPixels: 1e13, fileFormat: 'GeoTIFF', formatOptions: {cloudOptimized: true}});
// Nhãn A cho local/obia.py (0 = chưa có nhãn); obia.py tự nắn về lưới tệp chồng
Export.image.toDrive({image: labelA.unmask(0).clip(aoi).toByte(), description: 'DB2026_labelA_20m', folder: FOLDER,
  region: aoi, scale: SCALE, crs: UTM, maxPixels: 1e13, fileFormat: 'GeoTIFF', formatOptions: {cloudOptimized: true}});
// Mẫu phân tầng cho tập C: nhập vào công cụ web, chế độ đánh giá mù
Export.table.toDrive({
  collection: mapped.stratifiedSample({numPoints: 0, classBand: 'class', region: aoi, scale: SCALE, projection: UTM,
    seed: 11, classValues: CLASSES, classPoints: [80, 100, 50, 120, 50, 100, 50, 50, 50], geometries: true, tileScale: 16}),
  description: 'DB2026_mau_C', folder: FOLDER, fileFormat: 'CSV'});
