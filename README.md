# Bản đồ lớp phủ sử dụng đất tỉnh Điện Biên năm 2026

**Bản hiện hành (22/12/2026): 6 lớp** (HDB, LDB, FRS, AGRL, WS, OL), OA tham khảo 0,938 ± 0,033 trên 305 điểm do Claude gán mù. Định nghĩa lớp, cách làm và giới hạn: `runs/2026-12-22_6_lop/`; mã: `local/dac_trung_thoi_gian.py`, `local/phan_loai_6_lop.py`. Trang web và phần còn lại của README này vẫn mô tả bản v9 trước đó.

Bản v9: bản đồ 10 m, 7 lớp cộng lớp Hỗn giao cho vùng mô hình không chắc chắn (bản chốt v9, 20/12/2026: OA phần 7 lớp 0,706 ± 0,038 trên mẫu tham khảo do Claude gán; `runs/2026-12-20_v9_chot/`), từ Sentinel-2 L2A và Sentinel-1 RTC (hai hướng bay) của bộ ảnh Kaggle KVNC, phân loại có giám sát dựa trên đối tượng địa lý (GEOBIA: phân đoạn SLIC có tối ưu tham số, đặc trưng đối tượng hai cấp, Random Forest trên đối tượng, đặc trưng ngữ cảnh lấy từ ảnh); độ chính xác và diện tích hiệu chỉnh theo Olofsson et al. (2014). Nguồn bổ trợ chỉ dùng dữ liệu Việt Nam (lô rừng 2024 gồm loài cây trồng, ranh 45 xã, phường); không dùng sản phẩm phân loại toàn cầu. Ảnh nền Esri chỉ để nhìn khi gán mẫu. Đây là bản đồ lớp phủ, không quy đổi sang mã loại đất pháp lý.

**Bản đồ và công cụ chọn mẫu trên web:** https://testby28janta.github.io/DienBien_LULC_classification/ (mặc định chỉ xem; bấm "Chọn mẫu" hoặc mở đuôi `#chon-mau` để vẽ mẫu)

## Hệ thống lớp

| Mã | Lớp | Định nghĩa dùng khi gán mẫu | Nhãn từ lô rừng 2024 |
| --- | --- | --- | --- |
| 1 | Built-up | Đô thị, thị trấn và bản tập trung: mái, đường, sân cứng từ khoảng 20% đối tượng trở lên | Không; ứng viên tự động từ ảnh (`auto_label.py`) |
| 2 | Agriculture | Cây hằng năm: lúa nước, nương, màu; vườn cây lâu năm mới trồng chưa khép tán | maldlr 93 đến 96 |
| 3 | Industrial crops | Cây công nghiệp lâu năm: cà phê, mắc ca, cao su, chè; gộp vườn cây ăn quả tập trung (cùng phổ); đã khép tán hoặc thấy rõ hàng | Lô có loài cây trồng `sldlr` = C.su (cao su); mẫu B vẽ tay |
| 4 | Forest | Rừng tự nhiên, rừng trồng đã thành rừng (không gồm cao su) | maldlr 1 đến 76, trừ lô cao su |
| 5 | Shrub-grass | Cây bụi, cỏ, lau lách, cây gỗ tái sinh, nương bỏ hóa | maldlr 83 đến 92 (DT2, DT1) |
| 6 | Water | Sông, suối, hồ, hồ thủy điện, ao | maldlr 97; ứng viên tự động |
| 7 | Other land | Đất trống, đá lộ, bãi cát, đất san lấp, mỏ, công trường | Không; ứng viên tự động |

Bộ lớp chốt ngày 19/12/2026 thay bộ cũ (High/Low density buildup, Urban green space, Forest-shrub): ở 10 m, hai mức mật độ xây dựng và cây xanh đô thị không tách được bằng phổ; cỏ, cây bụi tách khỏi rừng để dùng được nhãn lô DT1, DT2; cây công nghiệp là vùng chuyên canh lớn của tỉnh (cà phê, mắc ca, cao su).

**Mọi lớp do mô hình phân từ dữ liệu ảnh** (S2, S1, DEM ALOS). Dữ liệu ngoài ảnh chỉ để dựa vào: lô rừng (lớp `F4_DBR_2024`, hiện trạng cuối 2024) là nhãn gợi ý cho huấn luyện: mẫu B ưu tiên khi trái nhau, đối tượng lẫn lớp bị bỏ, và nhãn lô bị bỏ nếu mô hình kiểm định chéo theo khối không thấy nó trên ảnh 2026 (xác suất ngoài fold dưới 0,3, `A_MIN_AGREE`); số liệu thống kê chỉ để so sánh. Mỗi đối tượng có thêm trung bình 6 kênh phân đoạn trong vùng 600 m × 600 m quanh nó (đặc trưng ngữ cảnh lấy từ ảnh).

## Quy trình và trạng thái

| Bước | Nội dung | Nơi trong repo | Trạng thái |
| --- | --- | --- | --- |
| 1 | Ranh 45 xã, phường và lô rừng 2024 từ tnr.vnforest.gov.vn | `local/tai_du_lieu_rung.py`, `data/DATA_SOURCES.md` | Script có kiểm thử; lô rừng đã tải trong trình duyệt, chưa xuất tệp |
| 2 | Tổ hợp đặc trưng 2026 trên máy từ ảnh Kaggle (S2 L2A, S1 RTC hai hướng, DEM) | `local/build_stack.py` | Đã chạy 18/12/2026 trên máy cloud: 14.908 × 18.558 điểm ảnh; 70,8% điểm ảnh trong tỉnh đủ 34 kênh (S2 phủ ~97%, S1 đi xuống chỉ ~78%: `obia.py --exclude-bands _desc_`) |
| 3 | Nhãn lô rừng 2024 (Agriculture, Forest, Shrub-grass, Water), mẫu B (công cụ web, mọi lớp), mẫu C (đánh giá mù) | `docs/index.html`, `data/samples/` | Công cụ web xong |
| 4a | Chọn tham số phân đoạn: Johnson & Xie (không tham chiếu), Clinton (theo đa giác mẫu B) | `local/seg_eval.py` | Đã chạy (chưa có mẫu B): GS nhỏ nhất ở 1 ha, compactness 0,5 |
| 3b | Mẫu B ứng viên tự động từ ảnh hai mùa cho lớp 1, 2, 5, 6, 7 (quy tắc NDVI, BSI, S1 VV, độ dốc; tỷ lệ bề mặt cứng theo đối tượng; bề mặt cứng quanh đối tượng trong ~700 m). Người giải đoán duyệt trên web, xóa ứng viên sai trước khi huấn luyện; không dùng làm mẫu C | `local/auto_label.py`, `data/samples/mau_B_auto.geojson` | Đã chạy 19/12/2026: 627 ứng viên (195, 153, 114, 34, 131); xem mẫu ngẫu nhiên thấy hợp lý, chưa duyệt từng mẫu |
| 4 | GEOBIA: phân đoạn, đặc trưng đối tượng (mean, std, hình dạng, trung bình cấp cha), Random Forest, kiểm định chéo theo khối 5 km, đặc trưng ngữ cảnh từ ảnh | `local/obia.py` (chính); `gee/` (đường cơ sở theo điểm ảnh) | Đã chạy thử trên tệp chồng hai mùa (873.059 đối tượng). Thêm mùa khô tăng F1 ở khối kiểm tra khoảng 2,5 điểm (Agriculture 0,855 → 0,881, rừng 0,863 → 0,887; cùng nhãn, cùng phân đoạn). Với mẫu B Claude duyệt (19/12/2026): F1 ở khối kiểm tra Built-up 0,99, Water 0,91, Other land 0,98, Forest 0,84, Agriculture 0,66, Shrub-grass 0,55 (so với nhãn lô, vốn nhiễu); Industrial crops mới 13 mẫu, bản đồ chỉ ra 480 ha. Chưa có mẫu C |
| 4b | Huấn luyện lại trên phân đoạn có sẵn: lô cao su trong dữ liệu rừng 2024 (`sldlr` = C.su) làm nhãn gợi ý lớp 3, mẫu B cây công nghiệp và mẫu sửa, kênh radar theo tháng | `local/retrain.py` | Đã chạy 19/12/2026 (`runs/2026-12-19_cay_cn_loai_rung/`, bản v4 là bản đồ chính): lớp 3 từ 860 lên 10.682 ha; 78% lô cao su ở khối kiểm tra được nhận đúng; độ chính xác người dùng lớp 3 ước 0,48–0,70 (24 điểm xem ảnh). Giữ một lớp rừng: thử chia 4 nhóm thì nhóm hiếm chỉ khớp mã lô 18–20% |
| 5 | Độ chính xác, diện tích hiệu chỉnh (UA, PA, OA, diện tích, CI 95%) | `python/olofsson.py`, `tests/` | Xong, có kiểm thử. Đánh giá tham khảo 19/12/2026, mẫu do Claude gán mù: bản đồ thử OA 0,634 ± 0,038 (n=530, `runs/2026-12-19_danh_gia_C_claude/`); bản đồ cuối (nhãn lô lọc theo ảnh mùa khô 2026, `local/loc_nhan_a.py`) OA 0,664 ± 0,036 (n=840, `runs/2026-12-19_danh_gia_C2/`); sau 4b (v4, ước lượng Stehman 2014 vì mẫu rút theo bản đồ cũ): 0,660 ± 0,038, mẫu C2 chưa có nhãn lớp 3 (`runs/2026-12-19_ra_soat/`); v6 (lọc nhãn nông nghiệp, sửa lỗi theo độ dốc): 0,693 ± 0,038 (`runs/2026-12-20_sua_doc/`); v7 (lọc nhãn theo vết phát, đốt từng ngày và độ xanh tháng 9-11): 0,707 ± 0,037 (`runs/2026-12-20_nong_nghiep/`); v8 (người dùng quyết định các nhóm chưa chắc chắn, thêm lớp Hỗn giao): phần 7 lớp 0,704 ± 0,038, cả bản đồ 0,671 ± 0,039 vì mẫu C2 không có lớp Hỗn giao (`runs/2026-12-20_v8_hon_giao/`); v9 bản chốt (nhóm Rừng/Bụi phân vân sang Rừng theo 9/12 điểm gán mù): phần 7 lớp 0,706 ± 0,038, cả bản đồ 0,682 ± 0,038 (`runs/2026-12-20_v9_chot/`). Cần người gán độc lập và thực địa cho số liệu chính thức |
| 6 | Thống kê 7 lớp theo 45 xã, phường | | Chưa làm |
| 7 | Biên tập bản đồ VN-2000 (EPSG:9205) | | Chưa làm |
| 6d | Tách cây CN khỏi Hỗn giao: 96 điểm gán mù trên ảnh Esri + S2 2026, thử huấn luyện lại | `runs/2026-12-20_cn_hon_giao/`, `docs/duyet/` | 20/12/2026: chưa tách được theo vị trí (huấn luyện lại: cây CN +507 ha, OA không đổi), không dùng. Nhóm C (Rừng/Bụi) 9/12 điểm là rừng → bản chốt v9 xếp vào Rừng. Thành phần Hỗn giao ước lượng: rừng 24.726, bụi 12.296, cây CN 4.246 ± 2.860, vườn nhà 2.988 ha |
| 8 | Lấp 6% diện tích không có lớp (mây mùa mưa): phân đoạn và phân loại riêng bằng ảnh mùa khô và S1 | `local/lap_vung_may.py` | Đã chạy 20/12/2026: lấp 57.400 ha, mô hình kênh mùa khô macro-F1 0,838; còn 230 ha không có lớp. Bản đồ v7 (`runs/2026-12-20_nong_nghiep/`), rồi v8 (`runs/2026-12-20_v8_hon_giao/`), bản chốt v9 (`runs/2026-12-20_v9_chot/`) |

## Dữ liệu nào được lên GitHub

GitHub chặn tệp trên 100 MiB, khuyến nghị repo dưới 1 GB; trang GitHub Pages tối đa 1 GB và băng thông mềm 100 GB mỗi tháng. Vì vậy ảnh khoa học không nằm trong repo, chỉ có sản phẩm hiển thị và kết quả nhỏ.

| Sản phẩm | Định dạng | Lên GitHub | Lưu ở đâu |
| --- | --- | --- | --- |
| Ảnh gốc S2 L2A, S1 RTC (Kaggle KVNC) | GeoTIFF đơn ngày | Không | Kaggle (CC0) và ổ máy; danh sách cảnh trong `scenes_manifest.csv` |
| Tệp chồng đặc trưng 2026 (34 kênh, 10 m) | COG int16, DEFLATE | Không (khoảng 6 GB) | Ổ máy; GEE asset khi cần; Zenodo khi công bố |
| Ảnh để nhìn khi chọn mẫu | Tiles XYZ WebP 8 bit, mức phóng 8 đến 13 | Có, `docs/tiles/<tên>/` | Tạo bằng `local/make_tiles.py` |
| Bản đồ phân loại 2026 | Tiles PNG (không mất dữ liệu, giữ đúng màu lớp) | Có, `docs/tiles/lulc_2026_cuoi/` | `make_tiles.py --classmap` |
| Bản đồ phân loại 2026 bản phân tích | COG uint8 có bảng màu | Không trong repo | Đính kèm GitHub Release hoặc Zenodo |
| Mẫu B, C | GeoJSON, CSV | Có | `data/samples/` |
| Ranh giới | GeoJSON | Có nếu nguồn cho phép chia sẻ | `docs/data/ranh_tinh.geojson` (trang tự nạp) |
| Kết quả mỗi lần chạy | JSON, CSV | Có | `runs/<ngày>_<thí nghiệm>/` |

Mức phóng 14 tương ứng khoảng 9 m mỗi điểm ảnh ở vĩ độ Điện Biên, sát độ phân giải 10 m; nên cắt z14 cho vùng 3 phường và z8 đến 13 cho toàn tỉnh để giữ dung lượng. `make_tiles.py` báo dung lượng từng lớp và dừng nếu `docs/` vượt 900 MB.

## Hợp đồng kênh của tệp chồng đặc trưng

Tệp do bước 2 tạo phải có đúng tên kênh (ghi trong mô tả kênh GeoTIFF) để `obia.py`, `seg_eval.py`, `make_tiles.py` và script GEE đọc được. Lưới: EPSG:32648, 10 m, gốc là bội số của 10 m (trùng lưới ảnh Kaggle). Kiểu int16, nodata -32768.

Ảnh vào, đọc kênh theo tên trong `src.descriptions`, không theo số thứ tự:

- Sentinel-2 L2A, 9 cảnh đơn ngày 22/9 đến 28/11/2026 (thư mục `sentinel_2/` của `kvnc-satellite-imagery-clean-2026`). Phản xạ = (DN + BOA_ADD_OFFSET) / 10000, BOA_ADD_OFFSET = -1000 với processing baseline từ 04.00; kiểm lại từng cảnh (bộ dữ liệu báo B02 phân vị 1 = 1137). Che theo SCL các mã 0, 1, 3, 8, 9, 10 trước khi lấy trung vị; ghi số quan sát hợp lệ vào `S2_n`.
- Sentinel-1 RTC gamma0 tuyến tính (VV, VH), quỹ đạo lên 26 (17 ngày, 06/6 đến 10/12/2026, bộ `kvnc-sentinel-1-asc26-2026`) và quỹ đạo xuống 164, 62 (thư mục `sentinel_1/` của bộ clean). Thống kê theo thời gian tính trên giá trị tuyến tính rồi đổi sang dB; không gộp hướng lên và hướng xuống. Trước khi gộp hai quỹ đạo xuống, so trung vị VH trên rừng ổn định giữa quỹ đạo 164 và 62: lệch quá 0,5 dB thì tách thành hai nhóm kênh.
- ALOS World 3D 30 m (AW3D30) phiên bản 3.2 của JAXA, kênh DSM, 6 ô 1° × 1° (N20 đến N22, E102 đến E103), tải không cần tài khoản qua JAXA Earth API (COG, bộ `JAXA.EORC_ALOS.PRISM_AW3D30.v3.2_global`, mức 3, 1"),, đưa về lưới 10 m bằng nội suy song tuyến. Đây là mô hình bề mặt (gồm cả tán rừng, nhà), nên độ dốc dưới rừng dày bị làm trơn; dùng làm đặc trưng, không dùng để tính thủy văn. Không dựng DEM từ ảnh: S1 RTC không còn pha để chạy InSAR, Sentinel-2 không chụp lập thể.
- Không dùng Landsat của bộ clean (30 m, ít cảnh).

| Nhóm | Tên kênh | Hệ số lưu |
| --- | --- | --- |
| S2 trung vị 22/9 đến 28/11 | `B02_med B03_med B04_med B05_med B06_med B07_med B08_med B8A_med B11_med B12_med` | phản xạ × 10000 |
| Chỉ số trên ảnh trung vị | `NDVI_med MNDWI_med NDBI_med NDRE_med BSI_med` | × 10000 |
| Số quan sát S2 hợp lệ | `S2_n` | số cảnh |
| S1 hướng lên (asc) | `VV_asc_med VH_asc_med VHVV_asc_med VV_asc_p10 VH_asc_p10 VV_asc_p90 VH_asc_p90` | dB × 100 |
| S1 hướng xuống (desc) | `VV_desc_med VH_desc_med VHVV_desc_med VV_desc_p10 VH_desc_p10 VV_desc_p90 VH_desc_p90` | dB × 100 |
| Địa hình | `elev slope northness eastness` | m; độ × 100; × 10000 |
| Mùa khô (tùy chọn, `--s2-dry --s1-asc-dry`; ghép sau 34 kênh trên) | `B02_dry … B12_dry`, `NDVI_dry MNDWI_dry NDBI_dry NDRE_dry BSI_dry`, `S2_n_dry`, `VV_ascdry_med … VH_ascdry_p90` | như kênh `_med` và `_asc_` tương ứng |

Tổng 34 kênh. Kênh phân đoạn (`SEG_BANDS` trong `obia.py`): `B04_med B08_med B11_med NDVI_med VV_asc_med VH_asc_med`.

Giới hạn thời gian: S2 mùa mưa chỉ có 22/9 đến 28/11/2026; khoảng 57.600 ha (6% tỉnh) không có quan sát S2 hợp lệ nào trong khoảng này (mây), nên được phân loại riêng bằng ảnh mùa khô và S1 (`local/lap_vung_may.py`). Mùa khô chỉ có 3 ngày S2 (12/1, 26/3, 12/4/2026), có mù khói đốt nương. Bộ ảnh ghi giấy phép CC0 trên Kaggle; ghi nguồn gốc dữ liệu Copernicus.

## Cách dùng

1. Chọn mẫu: mở trang web ở trên, bấm "Chọn mẫu". Mẫu lưu trong trình duyệt đang dùng; sau mỗi buổi bấm Xuất GeoJSON và đưa tệp vào `data/samples/`.
2. Ảnh: tải hai bộ Kaggle `hanhtmnguyen/kvnc-sentinel-1-asc26-2026` và `hanhtmnguyen/kvnc-satellite-imagery-clean-2026` (khoảng 21 GB) về ổ máy, dựng tệp chồng theo hợp đồng kênh.
   ```
   python local/build_stack.py --s2 D:/kvnc/sentinel_2 --s1-asc D:/kvnc/sentinel_1_asc26 --s1-desc D:/kvnc/sentinel_1 --dem D:/dem/aw3d30_v32_dienbien.tif --aoi D:/dienbien/rung_2024/ranh_tinh_dienbien_2025.geojson --out D:/dienbien/dienbien_features_2026.tif
   ```
   Cần khoảng 30 GB đĩa trống (21 GB ảnh, khoảng 6 GB tệp ra) và 8 GB RAM với `--tile 2048` (giảm `--tile 1024` nếu thiếu RAM). Kèm theo là tệp `.json` ghi số điểm ảnh đủ 34 kênh và số điểm ảnh không có quan sát S2.
   Dữ liệu rừng và ranh xã (chạy trên máy bạn, khoảng 452 lần gọi, nghỉ 1 giây mỗi lần; chạy lại được nếu đứt):
   ```
   python local/tai_du_lieu_rung.py --out D:/dienbien/rung_2024
   ```
   Ra `ranh_tinh_dienbien_2025.geojson`, `ranh_xa_dienbien_2025.geojson` (45 xã, phường) và `lo_rung_dienbien_2024.geojsonl` (mỗi dòng một lô, có thêm cột `lop_goi_y` theo bảng Hệ thống lớp; 0 không dùng làm nhãn). Đổi sang raster nhãn trên lưới tệp chồng:
   ```
   ogr2ogr -t_srs EPSG:32648 lo_rung_32648.gpkg lo_rung_dienbien_2024.geojsonl
   gdal_rasterize -a lop_goi_y -a_nodata 0 -ot Byte -tr 10 10 -te <xmin ymin xmax ymax của tệp chồng> lo_rung_32648.gpkg nhan_rung_2024.tif
   ```
3. Cắt tiles (OSGeo4W Shell hoặc môi trường có GDAL ≥ 3.6):
   ```
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B04_med,B03_med,B02_med --range 0 2500 --name s2_mau_that
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B11_med,B08_med,B04_med --range 0 4000 --name s2_gia_mau
   python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands VV_asc_med,VH_asc_med,VHVV_asc_med --range -2500 0 --name s1_asc
   ```
   Rồi commit `docs/tiles/` và `docs/layers.json`.
4. GEE (tùy chọn, chỉ cho đường cơ sở P0 theo điểm ảnh): tải tệp chồng, ranh tỉnh và `nhan_rung_2024.tif` lên làm asset, mẫu B làm table asset, sửa các đường dẫn đầu `gee/dienbien_lulc_2026.js`, chạy và bấm Run các task.
5. Chọn tham số phân đoạn (chạy trước, khi đã có vài chục đa giác mẫu B):
   ```
   python local/seg_eval.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson --out runs/2027-01_seg_eval
   ```
   Ra `seg_eval.csv` cho mọi tổ hợp kích thước đối tượng (0,25 đến 4 ha; lớp đô thị cần đối tượng nhỏ, thử thêm `--obj-ha 0.1 0.25`) và compactness; ưu tiên D nhỏ nhất khi có đa giác tham chiếu, GS nhỏ nhất khi chưa có. Ghi lý do chọn vào `runs/`.
6. Phân loại đối tượng (mô hình chính), với tham số vừa chọn:
   ```
   python local/obia.py --stack D:/dienbien/dienbien_features_2026.tif --train data/samples/mau_B.geojson --labels-a D:/dienbien/nhan_rung_2024.tif D:/dienbien/rung_2024/ranh_xa_dienbien_2025.geojson --out runs/2027-01_obia_05ha --obj-ha 0.5
   ```
   Ra `lulc_obia_2026.tif`, `segments.tif`, `metrics.json` (macro-F1 kiểm định chéo theo khối), `area_by_class.csv`, `objects.npz`, `mau_C_phan_tang.csv`. So thêm hai thang lân cận bằng macro-F1 kiểm định chéo theo khối. Thiếu RAM thì giảm `--tile`.
6b. Huấn luyện lại trên phân đoạn có sẵn (bản đồ chính v7), sau khi dựng kênh radar theo tháng, đặc trưng phát, đốt theo từng ngày ảnh mùa khô và lọc nhãn lô (`loc_nhan_a.py`):
   ```
   python local/s1_theo_thang.py --stack D:/dienbien/dienbien_features_2026_2mua.tif --s1 D:/kvnc_janmay/s1_asc --out D:/dienbien/s1_vh_mua_kho.tif
   python local/mua_kho_theo_ngay.py --s2 D:/kvnc_janmay/s2 --stack D:/dienbien/dienbien_features_2026_2mua.tif --out D:/dienbien/mua_kho_theo_ngay.tif
   python local/loc_nhan_a.py --labels D:/dienbien/nhan_rung_2024.tif --stack D:/dienbien/dienbien_features_2026_2mua.tif --theo-ngay D:/dienbien/mua_kho_theo_ngay.tif --out D:/dienbien/nhan_rung_2024_loc.tif
   python local/retrain.py --run runs/2027-01_obia_05ha --train data/samples/mau_B_claude_2026-12-19.geojson data/samples/mau_B_cay_cn_2026-12-19.geojson data/samples/mau_B_sua_lop3_2026-12-19.geojson data/samples/mau_B_sua_doc_2026-12-20.geojson data/samples/mau_B_dot_bo_hoa_2026-12-20.geojson --labels-a D:/dienbien/nhan_rung_2024_loc.tif --extra D:/dienbien/s1_vh_mua_kho.tif --out runs/2027-01_v7
   ```
   Lô cao su (`sldlr` = C.su) mang lớp 3 trong `nhan_rung_2024.tif` khi tải lô bằng `tai_du_lieu_rung.py` (đủ trường).
   Lấp vùng mây mùa mưa (bản đồ cuối v7):
   ```
   python local/lap_vung_may.py --stack D:/dienbien/dienbien_features_2026_2mua.tif --run runs/2027-01_v7 --aoi docs/data/ranh_tinh.geojson --out runs/2027-01_v7_lap
   ```
6c. Tách vùng chưa chắc chắn rồi áp quyết định của người dùng (bản đồ chốt v9; `retrain.py` và `lap_vung_may.py` ghi `tin_cay.tif`):
   ```
   python local/chua_chac_chan.py --map runs/2027-01_v7_lap/lulc_obia_2026.tif --tin-cay runs/2027-01_v7_lap/tin_cay.tif --stack D:/dienbien/dienbien_features_2026_2mua.tif --theo-ngay D:/dienbien/mua_kho_theo_ngay.tif --out runs/2027-01_v7_tach
   python local/ap_nhom.py --map runs/2027-01_v7_lap/lulc_obia_2026.tif --nhom runs/2027-01_v7_tach/nhom.tif --out runs/2027-01_v9 --gan 3=5,1=5,35=5,55=4,44=8,2=8,45=8,22=8,33=8,37=8,99=8
   ```
7. Đánh giá: nhập `mau_C_phan_tang.csv` (rút ngẫu nhiên phân tầng trên bản đồ OBIA) vào công cụ web (tập C), gán nhãn mù, xuất CSV, rồi `python python/olofsson.py mau_C.csv area_by_class.csv`. Bản đồ sau đó đổi (vd v4) mà vẫn dùng mẫu cũ thì dùng `stehman()` trong cùng tệp (xem `runs/2026-12-19_ra_soat/danh_gia_v4.py`).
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
