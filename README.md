# Bản đồ lớp phủ sử dụng đất tỉnh Điện Biên năm 2026

Bản đồ 9 lớp, 20 m, từ Sentinel-2 L1C, Sentinel-1 GRD và Copernicus DEM xử lý trên máy; phân loại có giám sát dựa trên đối tượng địa lý (GEOBIA: phân đoạn SLIC có tối ưu tham số, đặc trưng đối tượng hai cấp, Random Forest trên đối tượng); độ chính xác và diện tích hiệu chỉnh theo Olofsson et al. (2014); quy đổi sang mã loại đất Thông tư 08/2024/TT-BTNMT (sửa đổi bởi Thông tư 23/2025/TT-BNNMT). Ngoài ảnh Sentinel-1, Sentinel-2 và DEM Copernicus tự xử lý, đề tài chỉ dùng nguồn dữ liệu Việt Nam (lô rừng, ranh giới, số liệu kiểm kê); không dùng sản phẩm phân loại toàn cầu. Đây là bản đồ lớp phủ tham khảo, không thay thế bản đồ hiện trạng sử dụng đất pháp lý.

**Công cụ chọn mẫu trên web:** https://testby28janta.github.io/DienBien_LULC_classification/

## Quy trình và trạng thái

| Bước | Nội dung | Nơi trong repo | Trạng thái |
| --- | --- | --- | --- |
| 1 | Ranh giới và dữ liệu bổ trợ (ranh 45 xã, lô rừng 2024 từ tnr.vnforest.gov.vn) | `local/tai_du_lieu_rung.py`, `data/DATA_SOURCES.md` | Script có kiểm thử; chưa tải toàn bộ |
| 2 | Tổ hợp đặc trưng 2026 trên máy từ L1C, S1, DEM | `local/` | Chưa viết script; hợp đồng kênh ở dưới |
| 3 | Nhãn lô rừng 2024 (rừng tự nhiên, rừng trồng, cây tái sinh, mặt nước), mẫu B (công cụ web, mọi lớp), mẫu C (đánh giá mù) | `docs/index.html`, `data/samples/` | Công cụ web xong |
| 4a | Chọn tham số phân đoạn: Johnson & Xie (không tham chiếu), Clinton (theo đa giác mẫu B) | `local/seg_eval.py` | Có kiểm thử trên ảnh tổng hợp |
| 4 | GEOBIA: phân đoạn, đặc trưng đối tượng (mean, std, hình dạng, trung bình cấp cha), Random Forest, kiểm định chéo theo khối 5 km | `local/obia.py` (chính); `gee/` (đường cơ sở theo điểm ảnh) | Có kiểm thử trên ảnh tổng hợp, chưa chạy dữ liệu thật |
| 5 | Bản đồ 2026 (mỗi đối tượng một lớp, nên không cần lọc mảnh nhỏ) | `local/obia.py` | Như bước 4 |
| 6 | Độ chính xác, diện tích hiệu chỉnh | `python/olofsson.py`, `tests/` | Xong, có kiểm thử |
| 7 | Quy đổi mã đất, thống kê 45 xã | | Chưa làm |
| 8 | Biên tập bản đồ VN-2000 (EPSG:9205) | | Chưa làm |

## Dữ liệu nào được lên GitHub

GitHub chặn tệp trên 100 MiB, khuyến nghị repo dưới 1 GB; trang GitHub Pages tối đa 1 GB và băng thông mềm 100 GB mỗi tháng. Vì vậy ảnh khoa học không nằm trong repo, chỉ có sản phẩm hiển thị và kết quả nhỏ.

| Sản phẩm | Định dạng | Lên GitHub | Lưu ở đâu |
| --- | --- | --- | --- |
| Ảnh gốc S2 L1C (.SAFE), S1 GRD | gốc | Không | Ổ máy; mã sản phẩm ghi trong `scenes_manifest.csv` |
| Tệp chồng đặc trưng 2026 (~50 kênh) | COG int16, DEFLATE | Không (vài GB) | Ổ máy; GEE asset khi cần; Zenodo khi công bố |
| Ảnh để nhìn khi chọn mẫu | Tiles XYZ WebP 8 bit, mức phóng 8 đến 13 | Có, `docs/tiles/<tên>/` | Tạo bằng `local/make_tiles.py` |
| Bản đồ phân loại 2026 | Tiles PNG (không mất dữ liệu, giữ đúng màu lớp) | Có, `docs/tiles/lulc_2026/` | `make_tiles.py --classmap` |
| Bản đồ phân loại 2026 bản phân tích | COG uint8 có bảng màu | Không trong repo | Đính kèm GitHub Release hoặc Zenodo |
| Mẫu B, C | GeoJSON, CSV | Có | `data/samples/` |
| Ranh giới | GeoJSON | Có nếu nguồn cho phép chia sẻ | `docs/data/ranh_tinh.geojson` (trang tự nạp) |
| Kết quả mỗi lần chạy | JSON, CSV | Có | `runs/<ngày>_<thí nghiệm>/` |

Mức phóng 13 tương ứng khoảng 18 m mỗi điểm ảnh ở vĩ độ Điện Biên, sát độ phân giải 20 m; phóng to hơn thì trình duyệt tự kéo giãn, không cần cắt thêm. `make_tiles.py` báo dung lượng từng lớp và dừng nếu `docs/` vượt 900 MB.

## Hợp đồng kênh của tệp chồng đặc trưng

Tệp do bước 2 tạo phải có đúng tên kênh (ghi trong mô tả kênh GeoTIFF) để script GEE và `make_tiles.py` đọc được. Lưới: EPSG:32648, 20 m, gốc là bội số của 20 m. Kiểu int16, nodata -32768.

| Nhóm | Tên kênh | Hệ số lưu |
| --- | --- | --- |
| S2 mùa khô (01/01 đến 30/4 và 01/11 đến 31/12) | `B2_dry B3_dry B4_dry B5_dry B6_dry B7_dry B8_dry B8A_dry B11_dry B12_dry` | phản xạ × 10000 |
| Chỉ số mùa khô | `NDVI_dry MNDWI_dry NDBI_dry NDRE_dry NBR_dry FLOOD_dry` | × 10000 |
| S2 và chỉ số mùa mưa (01/5 đến 31/10) | như trên, hậu tố `_wet` | × 10000 |
| Mùa vụ cả năm | `NDVI_p10 NDVI_p50 NDVI_p90 NDVI_amp FLOOD_p90 NBR_p10` | × 10000 |
| Sentinel-1 | `VV_dry VH_dry VHVV_dry VV_wet VH_wet VHVV_wet VH_p10 VH_p90` | dB × 100 |
| Địa hình | `elev slope northness eastness` | m; độ × 100; × 10000 |

FLOOD = LSWI − NDVI. Phản xạ S2 L1C quy đổi bằng `(DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE` đọc từ metadata từng cảnh; nếu tự hiệu chỉnh khí quyển thì cả năm cùng một cách và ghi rõ mức xử lý. Thuộc tính asset: `end_date` (ngày cuối dữ liệu), `processing_level`.

## Cách dùng

1. Chọn mẫu: mở trang web ở trên. Mẫu lưu trong trình duyệt đang dùng; sau mỗi buổi bấm Xuất GeoJSON và đưa tệp vào `data/samples/`.
2. Dữ liệu rừng và ranh xã (chạy trên máy bạn, khoảng 452 lần gọi, nghỉ 1 giây mỗi lần; chạy lại được nếu đứt):
   ```
   python local/tai_du_lieu_rung.py --out D:/dienbien/rung_2024
   ```
   Ra `ranh_tinh_dienbien_2025.geojson`, `ranh_xa_dienbien_2025.geojson` (45 xã, phường) và `lo_rung_dienbien_2024.geojsonl` (mỗi dòng một lô, có thêm cột `lop_goi_y`: 4 rừng tự nhiên, 5 rừng trồng, 6 có cây tái sinh, 7 mặt nước, 0 không dùng làm nhãn). Đổi sang raster nhãn trên lưới tệp chồng:
   ```
   ogr2ogr -t_srs EPSG:32648 lo_rung_32648.gpkg lo_rung_dienbien_2024.geojsonl
   gdal_rasterize -a lop_goi_y -a_nodata 0 -ot Byte -tr 20 20 -te <xmin ymin xmax ymax của tệp chồng> lo_rung_32648.gpkg nhan_rung_2024.tif
   ```
3. Cắt tiles (OSGeo4W Shell hoặc môi trường có GDAL ≥ 3.6):
   ```
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B4_dry,B3_dry,B2_dry --range 0 2500 --name s2_kho_mau_that
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B11_dry,B8_dry,B4_dry --range 0 4000 --name s2_kho_gia_mau
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands VV_wet,VH_wet,VHVV_wet --range -2500 0 --name s1_mua_mua
   ```
   Rồi commit `docs/tiles/` và `docs/layers.json`.
4. GEE (tùy chọn, chỉ cho đường cơ sở P0 theo điểm ảnh): tải tệp chồng, ranh tỉnh và `nhan_rung_2024.tif` lên làm asset, mẫu B làm table asset, sửa các đường dẫn đầu `gee/dienbien_lulc_2026.js`, chạy và bấm Run các task.
5. Chọn tham số phân đoạn (chạy trước, khi đã có vài chục đa giác mẫu B):
   ```
   python local/seg_eval.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson --out runs/2027-01_seg_eval
   ```
   Ra `seg_eval.csv` cho mọi tổ hợp kích thước đối tượng (0,25 đến 4 ha) và compactness; ưu tiên D nhỏ nhất khi có đa giác tham chiếu, GS nhỏ nhất khi chưa có. Ghi lý do chọn vào `runs/`.
6. Phân loại đối tượng (mô hình chính), với tham số vừa chọn:
   ```
   python local/obia.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson --labels-a D:/dienbien/nhan_rung_2024.tif --out runs/2027-01_obia_1ha --obj-ha 1
   ```
   Ra `lulc_obia_2026.tif`, `segments.tif`, `metrics.json` (macro-F1 kiểm định chéo theo khối), `area_by_class.csv`, `objects.npz`, `mau_C_phan_tang.csv`. So thêm hai thang lân cận bằng macro-F1 kiểm định chéo theo khối. Thiếu RAM thì giảm `--tile`.
7. Đánh giá: nhập `mau_C_phan_tang.csv` (rút ngẫu nhiên phân tầng trên bản đồ OBIA) vào công cụ web (tập C), gán nhãn mù, xuất CSV, rồi `python python/olofsson.py mau_C.csv area_by_class.csv`.
8. Kiểm thử: `pip install -r requirements.txt` rồi `python -m pytest -q`.

## Bật GitHub Pages (một lần)

Settings → Pages → Build and deployment → Source: *Deploy from a branch* → Branch `main`, thư mục `/docs` → Save. Trang có địa chỉ ở đầu README sau khoảng một phút.

## Tài liệu tham khảo

- Olofsson, P. et al. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment* 148, 42-57. https://doi.org/10.1016/j.rse.2014.02.015
- Breiman, L. (2001). Random Forests. *Machine Learning* 45, 5-32. https://doi.org/10.1023/A:1010933404324
- Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40, 913-929. https://doi.org/10.1111/ecog.02881
- Achanta, R. et al. (2012). SLIC superpixels compared to state-of-the-art superpixel methods. *IEEE TPAMI* 34(11), 2274-2282. https://doi.org/10.1109/TPAMI.2012.120
- Blaschke, T. (2010). Object based image analysis for remote sensing. *ISPRS Journal of Photogrammetry and Remote Sensing* 65(1), 2-16. https://doi.org/10.1016/j.isprsjprs.2009.06.004
- Blaschke, T. et al. (2014). Geographic Object-Based Image Analysis: towards a new paradigm. *ISPRS J. Photogramm. Remote Sens.* 87, 180-191. https://doi.org/10.1016/j.isprsjprs.2013.09.014
- Ma, L. et al. (2017). A review of supervised object-based land-cover image classification. *ISPRS J. Photogramm. Remote Sens.* 130, 277-293. https://doi.org/10.1016/j.isprsjprs.2017.06.001
- Espindola, G. M. et al. (2006). Parameter selection for region-growing image segmentation algorithms using spatial autocorrelation. *Int. J. Remote Sens.* 27, 3035-3040. https://doi.org/10.1080/01431160600617194
- Johnson, B. & Xie, Z. (2011). Unsupervised image segmentation evaluation and refinement using a multi-scale approach. *ISPRS J. Photogramm. Remote Sens.* 66, 473-483. https://doi.org/10.1016/j.isprsjprs.2011.02.006
- Clinton, N. et al. (2010). Accuracy assessment measures for object-based image segmentation goodness. *Photogramm. Eng. Remote Sens.* 76, 289-299. https://doi.org/10.14358/PERS.76.3.289
- Ye, S., Pontius, R. G. & Rakshit, R. (2018). A review of accuracy assessment for object-based image analysis: from per-pixel to per-polygon approaches. *ISPRS J. Photogramm. Remote Sens.* 141, 137-147. https://doi.org/10.1016/j.isprsjprs.2018.04.002
