/*****************************************************************
 * BẢN ĐỒ LỚP PHỦ SỬ DỤNG ĐẤT TỈNH ĐIỆN BIÊN THÁNG 12 NĂM 2026 (mốc 31/12/2026)
 * Đầu vào: tệp chồng đặc trưng xử lý trên máy từ S2 L1C + S1 GRD + DEM (README, mục "Hợp đồng kênh"),
 * tải lên làm asset. Không dùng sản phẩm L2A. Trạng thái tháng 12 lấy từ kênh _end (01/11 đến 31/12/2026).
 * Nhãn: A = tự động từ các sản phẩm tham khảo đồng thuận; B = mẫu từ công cụ web (tùy chọn).
 * Sản phẩm tham khảo (Dynamic World, WorldCover, JRC GFC2020, Forest Typology, FDP, lô rừng TNR, IUCN) chỉ dùng để lọc nhãn A,
 * không làm đầu vào mô hình.
 * Lớp: 1 LUA, 2 HNK, 3 CLN, 4 rừng tự nhiên, 5 rừng trồng, 6 cây bụi/cỏ, 7 mặt nước, 8 xây dựng, 9 đất trống
 *****************************************************************/

var FEATURE_ASSET = 'projects/YOUR_PROJECT/assets/dienbien_features_2026';
var PROVINCE_ASSET = 'projects/YOUR_PROJECT/assets/ranh_tinh';   // docs/data/ranh_tinh.geojson tải lên làm table asset
var TNR_ASSET = '';            // lô hiện trạng rừng tnr.vnforest.gov.vn (table asset riêng tư); '' = bỏ qua
var TNR_CLASS_FIELD = 'db_class';   // trường số tự thêm: 4 lô rừng tự nhiên, 5 lô rừng trồng, 0 lô khác (README, bước 1)
var IUCN_ASSET = '';           // bản đồ lớp phủ IUCN Việt Nam (image asset); '' = bỏ qua
var IUCN_FROM = [], IUCN_TO = [];   // quy đổi mã chú giải IUCN sang lớp 1..9; mã không có trong bảng thì bỏ nhãn A ở đó
var SAMPLES_B_ASSET = '';       // vd 'projects/YOUR_PROJECT/assets/mau_B_2026' (GeoJSON từ công cụ web); '' = chỉ dùng A
var YEAR = 2026, SCALE = 20, N_TREES = 200, N_PER_CLASS = 1500, TEST_PCT = 20;
var FOLDER = 'GEE_DienBien_2026', UTM = 'EPSG:32648';
var CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9];
var PALETTE = ['FFFC82', 'FFF0B4', 'FFD2A0', 'AAFF32', 'B4FFB4', 'C8D2A0', 'B4FFFF', 'FFA0FF', 'E6E6C8'];

// ---------- 1. Ranh tỉnh và tệp chồng ----------
// Cùng tệp ranh với công cụ web: mẫu B đặt sát mép tỉnh trên web không bị cắt mất ở đây
var province = ee.FeatureCollection(PROVINCE_ASSET);
print('Ranh tinh: so doi tuong (phai la 1)', province.size());
var aoi = province.geometry();
var stack = ee.Image(FEATURE_ASSET).clip(aoi);
var bands = stack.bandNames();
var REQUIRED = ['FLOOD_p90', 'VH_p10', 'slope', 'B4_dry', 'B8_dry', 'B4_end', 'VH_end'];
print('Kenh thieu so voi hop dong (phai rong)', ee.List(REQUIRED).removeAll(bands));
print('So kenh', bands.size(), 'ngay cuoi du lieu (ban cuoi phai tu 2026-12-31)', stack.get('end_date'));

// ---------- 2. Nhãn tự động (A) từ các sản phẩm tham khảo đồng thuận ----------
var start = ee.Date.fromYMD(YEAR, 1, 1), end = ee.Date.fromYMD(YEAR + 1, 1, 1);
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(aoi).filterDate(start, end).select('label').mode();
// Cây ở tháng 11, 12: bỏ nhãn rừng nơi rừng bị phá hoặc khai thác trong năm (bản đồ thể hiện tháng 12)
var treesEnd = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(aoi).filterDate(ee.Date.fromYMD(YEAR, 11, 1), end)
  .select('label').mode().eq(1);
var wc = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var gfc = ee.Image('JRC/GFC2020_subtypes/V1').select('Map');
function prob(path) {
  var c = ee.ImageCollection(path).filterDate('2023-01-01', '2024-01-01').filterBounds(aoi);
  return ee.Image(ee.Algorithms.If(c.size().gt(0), c.select('probability').mosaic(), ee.Image(0))).unmask(0).rename('p');
}
var treeCrop = prob('projects/forestdatapartnership/assets/coffee/model_2025a')
  .max(prob('projects/forestdatapartnership/assets/rubber/model_2025a')).gt(0.9);
// Forest Typology 2020 (Google, CC-BY 4.0): xác suất 0..250 của 5 lớp; lớp 6 (đất khác) = 250 − tổng.
// forTy: 1 nguyên sinh, 2 tái sinh tự nhiên, 3 rừng trồng, 4 rừng trồng thâm canh, 5 cây công nghiệp và nông lâm kết hợp,
// 6 đất khác; 0 khi lớp thắng có xác suất dưới 0,5
var fty = ee.ImageCollection('projects/nature-trace/assets/forest_typology/forest_typology_2020_v1_0_collection')
  .filterBounds(aoi).mosaic();
var ftyP = fty.addBands(ee.Image(250).subtract(fty.reduce(ee.Reducer.sum()))).int();
var forTy = ftyP.toArray().arrayArgmax().arrayGet([0]).add(1)
  .updateMask(ftyP.reduce(ee.Reducer.max()).gte(125)).unmask(0);
var natFty = forTy.eq(1).or(forTy.eq(2)), plantFty = forTy.eq(3).or(forTy.eq(4));
// Hệ số lưu: FLOOD ×10000 (ngưỡng 0 không đổi), dB ×100, độ dốc ×100
var flooded = stack.select('FLOOD_p90').gt(0).or(stack.select('VH_p10').lt(-2100));
var slopeDeg = stack.select('slope').divide(100);
var cropBoth = dw.eq(4).and(wc.eq(40));
var labelA = ee.Image(0)
  .where(cropBoth.and(flooded).and(slopeDeg.lt(20)), 1)
  .where(cropBoth.and(flooded.not()), 2)
  .where(treeCrop.or(forTy.eq(5)).and(dw.eq(1).or(dw.eq(4)).or(dw.eq(5))), 3)
  .where(dw.eq(1).and(treesEnd).and(wc.eq(10)).and(gfc.eq(1).or(gfc.eq(10))).and(natFty).and(treeCrop.not()), 4)
  .where(dw.eq(1).and(treesEnd).and(wc.eq(10)).and(gfc.eq(20)).and(plantFty).and(treeCrop.not()), 5)
  .where(dw.eq(5).or(dw.eq(2)).and(wc.eq(20).or(wc.eq(30))).and(forTy.eq(6)), 6)
  .where(dw.eq(0).and(wc.eq(80)), 7)
  .where(dw.eq(6).and(wc.eq(50)), 8)
  .where(dw.eq(7).and(wc.eq(60)), 9)
  .selfMask().rename('class').toByte();

// Dữ liệu địa phương (tùy chọn): nơi có dữ liệu thì nhãn A phải khớp, không khớp thì bỏ điểm ảnh đó
if (TNR_ASSET !== '') {
  var t = ee.FeatureCollection(TNR_ASSET).reduceToImage([TNR_CLASS_FIELD], ee.Reducer.first()).unmask(0)
    .reproject(UTM, null, SCALE);
  var tnr = t.updateMask(t.focalMax(1, 'square', 'pixels').eq(t.focalMin(1, 'square', 'pixels')));   // bỏ dải 20 m sát ranh lô
  var forestA = labelA.eq(4).or(labelA.eq(5));
  labelA = labelA.updateMask(labelA.eq(tnr).or(forestA.not().and(tnr.eq(0))));
}
if (IUCN_ASSET !== '') {
  var iucn = ee.Image(IUCN_ASSET).remap(IUCN_FROM, IUCN_TO, 0).unmask(-1);   // 0 = mã chưa quy đổi, -1 = ngoài vùng phủ
  labelA = labelA.updateMask(iucn.eq(labelA).or(iucn.eq(-1)));
}
print('Diem anh nhan A theo lop (sau loc)', labelA.reduceRegion({reducer: ee.Reducer.frequencyHistogram(), geometry: aoi,
  scale: 100, maxPixels: 1e10, tileScale: 16}));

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
Map.addLayer(mapped, {min: 1, max: 9, palette: PALETTE}, 'LULC 12/2026');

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
  feature_asset: FEATURE_ASSET, province_asset: PROVINCE_ASSET, tnr_asset: TNR_ASSET, iucn_asset: IUCN_ASSET,
  samples_b_asset: SAMPLES_B_ASSET, n_trees: N_TREES, seed: 42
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
