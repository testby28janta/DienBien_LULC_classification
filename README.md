# Bản đồ lớp phủ sử dụng đất tỉnh Điện Biên năm 2026

Bản đồ 9 lớp, 20 m, từ Sentinel-2 L1C, Sentinel-1 GRD và Copernicus DEM xử lý trên máy; phân loại có giám sát dựa trên đối tượng (OBIA: phân đoạn SLIC, Random Forest trên đối tượng); độ chính xác và diện tích hiệu chỉnh theo Olofsson et al. (2014); quy đổi sang mã loại đất Thông tư 08/2024/TT-BTNMT (sửa đổi bởi Thông tư 23/2025/TT-BNNMT). Đây là bản đồ lớp phủ tham khảo, không thay thế bản đồ hiện trạng sử dụng đất pháp lý.

**Công cụ chọn mẫu trên web:** https://testby28janta.github.io/DienBien_LULC_classification/

## Quy trình và trạng thái

| Bước | Nội dung | Nơi trong repo | Trạng thái |
| --- | --- | --- | --- |
| 1 | Ranh giới và dữ liệu bổ trợ | `data/DATA_SOURCES.md`, `docs/data/` | Chờ ranh chính thức 45 xã |
| 2 | Tổ hợp đặc trưng 2026 trên máy từ L1C, S1, DEM | `local/` | Chưa viết script; hợp đồng kênh ở dưới |
| 3 | Mẫu A (tự động), B (công cụ web), C (đánh giá mù) | `docs/index.html`, `data/samples/` | Công cụ web xong |
| 4 | OBIA: phân đoạn, đặc trưng đối tượng, Random Forest, kiểm định chéo theo khối 5 km | `local/obia.py` (chính); `gee/` (nhãn A, đường cơ sở theo điểm ảnh) | Có kiểm thử trên ảnh tổng hợp, chưa chạy dữ liệu thật |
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
2. Cắt tiles (OSGeo4W Shell hoặc môi trường có GDAL ≥ 3.6):
   ```
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B4_dry,B3_dry,B2_dry --range 0 2500 --name s2_kho_mau_that
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B11_dry,B8_dry,B4_dry --range 0 4000 --name s2_kho_gia_mau
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands VV_wet,VH_wet,VHVV_wet --range -2500 0 --name s1_mua_mua
   ```
   Rồi commit `docs/tiles/` và `docs/layers.json`.
3. GEE (nhãn A và đường cơ sở theo điểm ảnh): tải tệp chồng lên làm asset, tải mẫu B (GeoJSON) làm table asset, sửa hai đường dẫn đầu `gee/dienbien_lulc_2026.js`, chạy và bấm Run các task; tải `DB2026_labelA_20m.tif` về máy.
4. Phân loại đối tượng (mô hình chính):
   ```
   python local/obia.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson --labels-a D:/dienbien/DB2026_labelA_20m.tif --out runs/2027-01_obia_1ha --obj-ha 1
   ```
   Ra `lulc_obia_2026.tif`, `segments.tif`, `metrics.json` (macro-F1 kiểm định chéo theo khối), `area_by_class.csv`, `objects.npz`, `mau_C_phan_tang.csv`. Chạy lại với `--obj-ha 0.5` và `2` để chọn thang phân đoạn theo macro-F1. Thiếu RAM thì giảm `--tile`.
5. Đánh giá: nhập `mau_C_phan_tang.csv` (rút ngẫu nhiên phân tầng trên bản đồ OBIA) vào công cụ web (tập C), gán nhãn mù, xuất CSV, rồi `python python/olofsson.py mau_C.csv area_by_class.csv`.
6. Kiểm thử: `pip install -r requirements.txt` rồi `python -m pytest -q`.

## Bật GitHub Pages (một lần)

Settings → Pages → Build and deployment → Source: *Deploy from a branch* → Branch `main`, thư mục `/docs` → Save. Trang có địa chỉ ở đầu README sau khoảng một phút.

## Tài liệu tham khảo

- Olofsson, P. et al. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment* 148, 42-57. https://doi.org/10.1016/j.rse.2014.02.015
- Breiman, L. (2001). Random Forests. *Machine Learning* 45, 5-32. https://doi.org/10.1023/A:1010933404324
- Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40, 913-929. https://doi.org/10.1111/ecog.02881
- Achanta, R. et al. (2012). SLIC superpixels compared to state-of-the-art superpixel methods. *IEEE TPAMI* 34(11), 2274-2282. https://doi.org/10.1109/TPAMI.2012.120
- Blaschke, T. (2010). Object based image analysis for remote sensing. *ISPRS Journal of Photogrammetry and Remote Sensing* 65(1), 2-16. https://doi.org/10.1016/j.isprsjprs.2009.06.004
