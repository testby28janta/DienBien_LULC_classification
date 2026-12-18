/*****************************************************************
 * BẢN ĐỒ LỚP PHỦ SỬ DỤNG ĐẤT TỈNH ĐIỆN BIÊN NĂM 2026
 * Đầu vào: tệp chồng đặc trưng xử lý trên máy từ S2 L1C + S1 GRD + DEM (README, mục "Hợp đồng kênh"),
 * tải lên làm asset. Không dùng sản phẩm L2A.
 * Vai trò: chạy Random Forest theo điểm ảnh làm đường cơ sở P0 để so với GEOBIA (local/obia.py).
 * Chỉ dùng nguồn Việt Nam: ranh tỉnh và lô rừng 2024 từ tnr.vnforest.gov.vn, mẫu B từ công cụ web.
 * Lớp phủ (mã của đề tài, quy đổi sang mã TT 08/2024 ở bước 7): 1 lúa nước, 2 cây hằng năm, 3 cây lâu năm, 4 rừng tự nhiên, 5 rừng trồng, 6 cây bụi/cỏ, 7 mặt nước, 8 xây dựng, 9 đất trống
 *****************************************************************/

var FEATURE_ASSET = 'projects/YOUR_PROJECT/assets/dienbien_features_2026';
var PROVINCE_ASSET = 'projects/YOUR_PROJECT/assets/ranh_tinh_dienbien_2025';   // từ local/tai_du_lieu_rung.py
var LO_RUNG_ASSET = 'projects/YOUR_PROJECT/assets/nhan_rung_2024';            // raster lop_goi_y (4, 5, 6, 7), xem README
var SAMPLES_B_ASSET = '';       // vd 'projects/YOUR_PROJECT/assets/mau_B_2026' (GeoJSON từ công cụ web); '' = chỉ dùng lô rừng
var SCALE = 20, N_TREES = 200, N_PER_CLASS = 1500, TEST_PCT = 20;
var FOLDER = 'GEE_DienBien_2026', UTM = 'EPSG:32648';
var CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9];
var PALETTE = ['FFFC82', 'FFF0B4', 'FFD2A0', 'AAFF32', 'B4FFB4', 'C8D2A0', 'B4FFFF', 'FFA0FF', 'E6E6C8'];

// ---------- 1. Ranh tỉnh và tệp chồng (chỉ nguồn Việt Nam và ảnh tự xử lý) ----------
var aoi = ee.FeatureCollection(PROVINCE_ASSET).geometry();
var stack = ee.Image(FEATURE_ASSET).clip(aoi);
var bands = stack.bandNames();
print('Kenh thieu so voi hop dong (phai rong)', ee.List(['B4_dry', 'B8_dry', 'slope']).removeAll(bands));
print('So kenh', bands.size(), 'ngay cuoi du lieu', stack.get('end_date'));

// ---------- 2. Nhãn từ lô rừng 2024 (Cục Lâm nghiệp và Kiểm lâm) ----------
var labelA = ee.Image(LO_RUNG_ASSET).rename('class').selfMask().toByte();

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
  // lớp 1, 2, 3, 8, 9 chỉ có nhãn từ mẫu B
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
Map.addLayer(labelA, {min: 1, max: 9, palette: PALETTE}, 'Nhan lo rung 2024', false);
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
// Mẫu phân tầng cho tập C: nhập vào công cụ web, chế độ đánh giá mù
Export.table.toDrive({
  collection: mapped.stratifiedSample({numPoints: 0, classBand: 'class', region: aoi, scale: SCALE, projection: UTM,
    seed: 11, classValues: CLASSES, classPoints: [80, 100, 50, 120, 50, 100, 50, 50, 50], geometries: true, tileScale: 16}),
  description: 'DB2026_mau_C', folder: FOLDER, fileFormat: 'CSV'});
