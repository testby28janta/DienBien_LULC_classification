# Bản đồ lớp phủ sử dụng đất tỉnh Điện Biên tháng 12 năm 2026

Bản đồ 9 lớp, độ phân giải 20 m, thể hiện hiện trạng toàn tỉnh Điện Biên tháng 12 năm 2026. Đầu vào là Sentinel-2 L1C, Sentinel-1 GRD và Copernicus DEM, xử lý trên máy. Phân loại bằng Random Forest; độ chính xác và diện tích hiệu chỉnh theo Olofsson et al. (2014); quy đổi sang mã loại đất Thông tư 08/2024/TT-BTNMT (sửa đổi bởi Thông tư 23/2025/TT-BNNMT). Đây là bản đồ lớp phủ tham khảo, không thay thế bản đồ hiện trạng sử dụng đất pháp lý.

**Công cụ chọn mẫu trên web:** https://testby28janta.github.io/DienBien_LULC_classification/

## Tổng quan đề tài

- **Mục tiêu:** bản đồ lớp phủ toàn tỉnh tại thời điểm tháng 12/2026 (mốc 31/12/2026, cùng mốc với thống kê đất đai và công bố hiện trạng rừng hằng năm), kèm độ chính xác (OA, UA, PA), diện tích từng lớp có khoảng tin cậy 95%, mã loại đất tương ứng và thống kê theo 45 xã, phường.
- **Phạm vi:** tỉnh Điện Biên (không sáp nhập năm 2025), 45 xã, phường theo Nghị quyết 1661/NQ-UBTVQH15 (từ 01/7/2025). Lưới UTM 48N (EPSG:32648), 20 m.
- **Nguyên tắc:** ảnh xử lý từ mức L1C, không dùng sản phẩm L2A. Huấn luyện và kiểm tra tách theo khối 5 km để tránh tự tương quan không gian (Roberts et al., 2017). Độ chính xác cuối cùng chỉ tính trên mẫu C gán nhãn mù.
- **Mốc thời gian:** chuỗi ảnh cả năm 2026 cho đặc trưng mùa vụ; trạng thái tháng 12 lấy từ tổ hợp 01/11 đến 31/12/2026 (kênh `_end`). Nơi đổi lớp trong năm (phá rừng làm nương, khai thác rừng trồng, xây dựng) được xếp theo trạng thái tháng 12, và mẫu B, C cũng gán theo trạng thái đó. Ảnh chỉ đủ sau 31/12/2026 nên lần chạy cuối làm vào tháng 1/2027.

| Phím | Mã | Lớp |
| --- | --- | --- |
| 1 | LUA | Lúa nước |
| 2 | HNK | Cây hằng năm, nương |
| 3 | CLN | Cây lâu năm |
| 4 | LNP | Rừng tự nhiên |
| 5 | RSX | Rừng trồng |
| 6 | DCS | Cây bụi, cỏ, tái sinh |
| 7 | MNC | Mặt nước |
| 8 | PNN | Đất xây dựng |
| 9 | BCS | Đất trống, đá lộ |

Màu lớp theo Phụ lục V Thông tư 08/2024 (lớp 6 đổi sang xám lục để thấy trên nền ảnh), dùng chung cho web, GEE và `make_tiles.py`.

## Dữ liệu sử dụng

| Dữ liệu | Vai trò | Lưu ở đâu |
| --- | --- | --- |
| Sentinel-2 L1C 2026 | Kênh phổ, chỉ số đầu năm, mùa mưa, cuối năm (trạng thái tháng 12), mùa vụ | Ổ máy (không lên GitHub) |
| Sentinel-1 GRD IW 2026 | VV, VH, VH−VV (dB) ba kỳ | Ổ máy |
| Copernicus DEM GLO-30 | Độ cao, độ dốc, hướng dốc; Terrain Flattening cho S1 | Ổ máy |
| Dynamic World 2026, ESA WorldCover 2021, JRC GFC2020, Forest Typology 2020 (Google, 6 lớp kiểu rừng), Forest Data Partnership cà phê, cao su | Chỉ để tạo nhãn tự động A, không làm đầu vào mô hình | Danh mục GEE |
| Lô hiện trạng rừng từ [tnr.vnforest.gov.vn](https://tnr.vnforest.gov.vn/) | Lọc nhãn A lớp rừng tự nhiên, rừng trồng; mục đích sử dụng rừng (đặc dụng, phòng hộ, sản xuất) cho bước 7; so sánh với số liệu công bố hiện trạng rừng | Ổ máy và GEE asset riêng tư, không lên GitHub |
| Bản đồ lớp phủ IUCN Việt Nam | Thêm một nguồn đồng thuận cho nhãn A; so sánh với bản đồ 2026 | Ổ máy và GEE asset; lên GitHub chỉ khi giấy phép cho phép |
| Ranh tỉnh và 45 xã, phường (OpenStreetMap, bản tạm) | Vùng nghiên cứu (web và GEE dùng chung), hiển thị, thống kê theo xã | `docs/data/` |
| Ảnh Esri World Imagery | Tham khảo độ phân giải cao khi giải đoán (ngày chụp không phải 2026) | Dịch vụ trực tuyến |

Nguồn, tham số truy vấn, ngày tải và giấy phép: [`data/DATA_SOURCES.md`](data/DATA_SOURCES.md).

**Sản phẩm và nơi lưu.** GitHub chặn tệp trên 100 MiB; GitHub Pages tối đa 1 GB. Vì vậy ảnh khoa học không nằm trong repo:

| Sản phẩm | Định dạng | Nơi lưu |
| --- | --- | --- |
| Tệp chồng đặc trưng 2026 (~70 kênh, vài GB) | COG int16, DEFLATE | Ổ máy; GEE asset; Zenodo khi công bố |
| Ảnh 2026 để nhìn khi chọn mẫu | Tiles XYZ WebP 8 bit, mức phóng 8 đến 13 | `docs/tiles/<tên>/` (tạo bằng `local/make_tiles.py`) |
| Bản đồ phân loại 2026 | Tiles PNG giữ đúng màu lớp; bản phân tích COG uint8 | Tiles trong `docs/tiles/lulc_2026/`; COG ở GitHub Release hoặc Zenodo |
| Mẫu B, C | GeoJSON, CSV | `data/samples/` |
| Kết quả mỗi lần chạy | JSON, CSV | `runs/<ngày>_<thí nghiệm>/` |

## Quy trình nghiên cứu

```mermaid
flowchart TD
  S2["Sentinel-2 L1C 2026"] --> F
  S1["Sentinel-1 GRD 2026"] --> F
  DEM["Copernicus DEM GLO-30"] --> F
  F["Bước 2: Tổ hợp đặc trưng 2026<br/>~70 kênh int16, 20 m, trên máy"]
  R["Bước 1: Ranh tỉnh, 45 xã<br/>docs/data"]
  REF["Dynamic World, WorldCover, JRC GFC2020,<br/>Forest Typology 2020, FDP"]
  LOC["Lô rừng TNR,<br/>bản đồ lớp phủ IUCN VN"]
  F -->|make_tiles.py| T["Tiles ảnh 2026<br/>docs/tiles"]
  T --> W["Công cụ web"]
  R --> W
  F --> A["Bước 3a: Mẫu A tự động<br/>1.500 điểm mỗi lớp"]
  REF --> A
  LOC -->|lọc| A
  W --> B["Bước 3b: Mẫu B giải đoán<br/>ít nhất 200 mẫu mỗi lớp"]
  R --> G
  A --> G["Bước 4: Random Forest trong GEE<br/>tách khối 5 km"]
  B --> G
  G --> M["Bước 5: Bản đồ tháng 12/2026<br/>lọc vùng nhỏ, COG 20 m"]
  M --> C["Bước 3c: Mẫu C phân tầng<br/>650 điểm"]
  C --> WB["Công cụ web<br/>đánh giá mù"]
  WB --> O["Bước 6: Olofsson<br/>OA, UA, PA, diện tích CI 95%"]
  M --> O
  O --> Q["Bước 7: Quy đổi mã đất,<br/>thống kê 45 xã"]
  LOC -->|loại rừng theo mục đích| Q
  Q --> V["Bước 8: Biên tập bản đồ VN-2000"]
```

| Bước | Làm gì | Tệp | Trạng thái |
| --- | --- | --- | --- |
| 1. Ranh giới và dữ liệu địa phương | Ranh tỉnh và 45 xã, phường từ OpenStreetMap trong `docs/data/`; tải `ranh_tinh.geojson` lên GEE làm table asset để web và GEE dùng cùng một vùng nghiên cứu. Lô rừng TNR: trong QGIS thêm trường số `db_class` (4 lô rừng tự nhiên, 5 lô rừng trồng, 0 lô còn lại) theo trường nguồn gốc rừng hoặc mã trạng thái của bộ dữ liệu, rồi tải lên làm table asset riêng tư. Bản đồ IUCN: tải lên làm image asset một kênh, khai báo nodata khi tải, lập bảng quy đổi mã chú giải sang lớp 1 đến 9 | `docs/data/`, `data/DATA_SOURCES.md` | Ranh tạm xong; chờ hồ sơ địa giới chính thức. Lô TNR, IUCN: chờ chuẩn bị |
| 2. Tổ hợp đặc trưng | Từ L1C, GRD, DEM tạo một COG ~70 kênh: phổ và chỉ số ba kỳ (đầu năm, mùa mưa, cuối năm 01/11 đến 31/12), phân vị NDVI cả năm, tán xạ S1, địa hình (xem [Hợp đồng kênh](#hợp-đồng-kênh-của-tệp-chồng-đặc-trưng)) | `local/` | Chưa viết script |
| 3. Lấy mẫu | **A:** điểm ảnh mà các sản phẩm tham khảo đồng thuận, cộng quy tắc ngập và độ dốc, lấy phân tầng trong GEE. Nhãn rừng còn phải là cây trong Dynamic World tháng 11, 12. Forest Typology tách rừng tự nhiên (nguyên sinh, tái sinh), rừng trồng, cây công nghiệp; chỉ dùng nơi lớp thắng có xác suất từ 0,5. Có lô TNR thì lớp rừng phải khớp lô (bỏ dải 20 m sát ranh lô); có bản đồ IUCN thì nhãn phải khớp bản đồ đó. **B:** giải đoán trên công cụ web. **C:** 650 điểm phân tầng theo lớp bản đồ, gán nhãn mù trên web theo trạng thái tháng 12/2026 | `gee/`, `docs/index.html`, `data/samples/` | Công cụ web xong |
| 4. Phân loại | Random Forest 200 cây trên mẫu A và B; thí nghiệm E0 đến E7. Khối 5 km có `blk_hash` dưới 20 (~20%) là khối kiểm tra; web và GEE dùng chung công thức băm | `gee/dienbien_lulc_2026.js` | Script có, chưa chạy trên asset thật |
| 5. Bản đồ | Phân loại toàn tỉnh, trạng thái tháng 12/2026; vùng dưới 12 điểm ảnh (~0,5 ha) nhận lớp phổ biến nhất trong ô 3×3; xuất COG, chỉ số và mẫu C. Độ khớp ở đây đo với nhãn A, B, chưa phải độ chính xác thật | `gee/` | Như bước 4 |
| 6. Độ chính xác | Mẫu C đã gán nhãn và diện tích bản đồ từng lớp → OA, UA, PA, diện tích hiệu chỉnh kèm CI 95%. Đối chiếu diện tích rừng với số liệu công bố hiện trạng rừng (TNR) và với bản đồ IUCN; đây là so sánh, không phải độ chính xác | `python/olofsson.py`, `tests/` | Xong, có kiểm thử |
| 7. Quy đổi, thống kê | Mã loại đất theo Thông tư 08/2024: đất rừng chia đặc dụng, phòng hộ, sản xuất theo mục đích sử dụng của lô TNR; diện tích theo 45 xã | | Chưa làm |
| 8. Biên tập | Bản đồ VN-2000 (EPSG:9205) | | Chưa làm |

## Công cụ chọn mẫu trên web

Trang tĩnh trên GitHub Pages, không cần tài khoản. **Mẫu chỉ lưu trong trình duyệt đang dùng** (localStorage): xuất GeoJSON sau mỗi buổi và đưa vào `data/samples/`. Đổi máy hoặc trình duyệt thì nhập lại tệp đã xuất.

**Bố cục.** Thanh bên trái, từ trên xuống: tập mẫu và công cụ; bảng *Lớp và số mẫu*; độ tin cậy, người giải đoán, ghi chú; *Lớp bản đồ*; *Nhập tệp*; *Xuất*. Bản đồ bên phải có chú giải (góc dưới trái) và thanh trạng thái (góc dưới phải: tọa độ, tên xã, khối 5 km là kiểm tra hay huấn luyện).

### Chọn mẫu huấn luyện (tập B)

1. Chọn **B huấn luyện**, rồi bật lớp ảnh cuối năm 2026 (kênh `_end`) trong *Lớp bản đồ*; lớp đầu năm, mùa mưa giúp nhận ra mùa vụ. Gán lớp theo trạng thái tháng 12/2026. Ảnh Esri chỉ để tham khảo chi tiết.
2. Chọn lớp: bấm vào hàng trong bảng *Lớp và số mẫu* hoặc nhấn phím 1 đến 9.
3. Điền độ tin cậy (3 chắc chắn, 2 khá, 1 nghi ngờ), người giải đoán, ghi chú nếu cần. Các giá trị này gắn vào mẫu đặt kế tiếp.
4. Đặt mẫu:
   - **Điểm (P):** bấm lên bản đồ.
   - **Đa giác (G):** bấm từng đỉnh; nhấp đúp hoặc Enter để xong, Esc để hủy.
5. Mẫu vừa đặt được chọn sẵn; khung bên dưới công cụ cho biết khối, xã, diện tích, độ tin cậy. Dùng **Chọn (S)** để bấm vào mẫu cũ, nhấn phím số để đổi lớp, Delete để xóa. **Hoàn tác** (Ctrl+Z) lùi tối đa 50 bước trong phiên đang mở.

Bảng *Lớp và số mẫu* đếm mẫu B, diện tích đa giác B (ha) và số mẫu C đã gán theo từng lớp. Thanh dưới tên lớp là tiến độ tới 200 mẫu B, chuyển xanh khi đủ. Giữ đa giác nhỏ (dưới 1 ha) và gọn trong một khối 5 km; trang cảnh báo khi đa giác cắt qua nhiều khối, lớn hơn 2 ha, hoặc khi điểm C nằm cùng khối với mẫu B.

### Đánh giá mù (tập C)

1. Ở *Nhập tệp*, chọn `DB2026_mau_C.csv` xuất từ GEE (cột `.geo` hoặc `lat`, `lon`; `map_class` hoặc `class`). Các điểm vào tập C.
2. Chọn **C đánh giá mù**. Trang ẩn mẫu B và mọi lớp đánh dấu *Là bản đồ phân loại*. Bản đồ không nhận thêm điểm mới.
3. Mỗi điểm là ô 60 m × 60 m (3×3 điểm ảnh 20 m). Gán theo trạng thái tháng 12/2026 trên lớp ảnh cuối năm, không theo ảnh Esri. Nhấn phím số để gán lớp; trang ghi độ tin cậy, người giải đoán, ghi chú và tự chuyển tới điểm chưa gán kế tiếp (phóng tới ít nhất mức 16). **Trước**, **Sau** để duyệt lại; N tới điểm chưa gán kế tiếp.
4. Xong thì bấm **CSV mẫu C** (cột `id, src_id, lon, lat, map_class, ref_class, conf, interp, note`) để chạy bước 6.

### Lớp bản đồ

- **Ảnh nền:** Esri hoặc OpenStreetMap.
- **Lớp ảnh của bạn:** các lớp khai báo trong `docs/layers.json` tự hiện, mỗi lớp có ô bật tắt, thanh độ mờ và nút Xóa. *Thêm lớp ảnh của bạn* nhận địa chỉ XYZ có `{z}`, `{x}`, `{y}`; đánh dấu TMS nếu cắt bằng gdal2tiles không có `--xyz`.
- **Ranh tỉnh, làm tối vùng ngoài tỉnh, ranh 45 xã, phường:** nằm trên mọi lớp ảnh, dưới các mẫu. Ô *Ranh tỉnh hoặc xã khác* ở *Nhập tệp* thay đường ranh tỉnh và vùng làm tối bằng tệp GeoJSON của bạn; ranh xã có sẵn vẫn giữ.
- **Lưới khối 5 km** (UTM 48N, hiện từ mức phóng 10): ô viền đỏ là khối kiểm tra.

### Xuất, nhập, xóa

| Nút | Tệp | Dùng cho |
| --- | --- | --- |
| GeoJSON mẫu B | `mau_B_<thời gian>.geojson`: `class` 1 đến 9, `code`, `conf`, `interp`, `note`, `created`, `block`, `blk_hash`, `split`, `area_ha` | Table asset cho GEE (bước 4) |
| CSV mẫu C | `mau_C_<thời gian>.csv` | `python/olofsson.py` (bước 6) |
| GeoJSON tất cả | Mẫu B và C có nhãn | Lưu trữ, chuyển sang máy khác |

*Nhập tệp → Mẫu* nhận lại GeoJSON đã xuất (giữ nguyên tập B, C) hoặc CSV từ GEE (vào tập C). **Xóa toàn bộ mẫu…** cần bấm hai lần trong 3 giây; Hoàn tác khôi phục được.

### Phím tắt

| Phím | Việc |
| --- | --- |
| 1 đến 9 | Chọn lớp; với mẫu đang chọn (công cụ Chọn) hoặc điểm C: gán lớp |
| P, G, S | Công cụ Điểm, Đa giác, Chọn |
| Enter, Esc | Xong, hủy đa giác đang vẽ |
| Delete | Xóa mẫu đang chọn |
| N | Điểm C chưa gán kế tiếp |
| Ctrl+Z | Hoàn tác |

### Chạy trên máy và thêm ảnh 2026

Chạy thử: trong thư mục `docs` chạy `python -m http.server 8000` rồi mở `http://localhost:8000`.

Cắt tiles từ tệp chồng đặc trưng (OSGeo4W Shell hoặc môi trường có GDAL ≥ 3.6). Script tự thêm lớp vào `docs/layers.json`, báo dung lượng và dừng nếu `docs/` vượt 900 MB:

```
python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B4_end,B3_end,B2_end --range 0 2500 --name s2_cuoi_nam_mau_that
python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B11_end,B8_end,B4_end --range 0 4000 --name s2_cuoi_nam_gia_mau
python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands B4_dry,B3_dry,B2_dry --range 0 2500 --name s2_dau_nam_mau_that
python local/make_tiles.py --src D:/dienbien/dienbien_features_2026.tif --bands VV_wet,VH_wet,VHVV_wet --range -2500 0 --name s1_mua_mua
python local/make_tiles.py --src D:/dienbien/lulc_2026_20m.tif --classmap --name lulc_2026
```

Rồi commit `docs/tiles/` và `docs/layers.json`. Mức phóng 13 tương ứng khoảng 18 m mỗi điểm ảnh ở vĩ độ Điện Biên, sát độ phân giải 20 m.

## Chạy GEE, đánh giá và kiểm thử

1. **GEE:** tải lên làm asset: tệp chồng đặc trưng (image), `docs/data/ranh_tinh.geojson` (table), mẫu B đã xuất (table). Tùy chọn: lô rừng TNR (table) và bản đồ IUCN (image). Sửa `FEATURE_ASSET`, `PROVINCE_ASSET`, `SAMPLES_B_ASSET`, và nếu có thì `TNR_ASSET`, `IUCN_ASSET`, `IUCN_FROM`, `IUCN_TO` ở đầu `gee/dienbien_lulc_2026.js`, chạy khi tệp chồng có `end_date` từ 2026-12-31 (bảng *Diem anh nhan A theo lop* cho biết lớp nào còn ít nhãn A sau khi lọc), rồi bấm Run các task (chỉ số, bản đồ COG, mẫu C).
2. **Đánh giá:** gán nhãn mù mẫu C trên web, xuất CSV, rồi `python python/olofsson.py mau_C.csv area_by_class.csv` (`area_by_class.csv` có cột `class`, `area_ha`).
3. **Kiểm thử:** `pip install -r requirements.txt` rồi `python -m pytest -q`.

## Hợp đồng kênh của tệp chồng đặc trưng

Tệp do bước 2 tạo phải có đúng tên kênh (ghi trong mô tả kênh GeoTIFF) để script GEE và `make_tiles.py` đọc được. Lưới: EPSG:32648, 20 m, gốc là bội số của 20 m. Kiểu int16, nodata -32768.

| Nhóm | Tên kênh | Hệ số lưu |
| --- | --- | --- |
| S2 khô đầu năm (01/01 đến 30/4/2026) | `B2_dry B3_dry B4_dry B5_dry B6_dry B7_dry B8_dry B8A_dry B11_dry B12_dry` | phản xạ × 10000 |
| Chỉ số khô đầu năm | `NDVI_dry MNDWI_dry NDBI_dry NDRE_dry NBR_dry FLOOD_dry` | × 10000 |
| S2 và chỉ số mùa mưa (01/5 đến 31/10/2026) | như trên, hậu tố `_wet` | × 10000 |
| S2 và chỉ số cuối năm (01/11 đến 31/12/2026), trạng thái tháng 12 | như trên, hậu tố `_end` | × 10000 |
| Mùa vụ cả năm | `NDVI_p10 NDVI_p50 NDVI_p90 NDVI_amp FLOOD_p90 NBR_p10` | × 10000 |
| Sentinel-1 | `VV_dry VH_dry VHVV_dry VV_wet VH_wet VHVV_wet VV_end VH_end VHVV_end VH_p10 VH_p90` | dB × 100 |
| Địa hình | `elev slope northness eastness` | m; độ × 100; × 10000 |

FLOOD = LSWI − NDVI. Phản xạ S2 L1C quy đổi bằng `(DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE` đọc từ metadata từng cảnh; nếu tự hiệu chỉnh khí quyển thì cả năm cùng một cách và ghi rõ mức xử lý. Thuộc tính asset: `end_date` (ngày cuối dữ liệu, bản cuối phải từ 2026-12-31), `processing_level`.

## Bật GitHub Pages (một lần)

Settings → Pages → Build and deployment → Source: *Deploy from a branch* → Branch `main`, thư mục `/docs` → Save. Trang có địa chỉ ở đầu README sau khoảng một phút.

## Tài liệu tham khảo

- Olofsson, P. et al. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment* 148, 42-57. https://doi.org/10.1016/j.rse.2014.02.015
- Breiman, L. (2001). Random Forests. *Machine Learning* 45, 5-32. https://doi.org/10.1023/A:1010933404324
- Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40, 913-929. https://doi.org/10.1111/ecog.02881
