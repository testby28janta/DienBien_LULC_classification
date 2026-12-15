# Nguồn dữ liệu

Ghi mỗi lần tải: nguồn, tham số truy vấn, ngày tải, giấy phép. Ảnh gốc không lưu trong repo.

| Dữ liệu | Nguồn | Dùng ở bước | Ghi chú |
| --- | --- | --- | --- |
| Sentinel-2 L1C 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy) | Cả năm 2026; kỳ 01/11 đến 31/12/2026 cho trạng thái tháng 12. Ghi mã sản phẩm, processing baseline, RADIO_ADD_OFFSET, QUANTIFICATION_VALUE vào `runs/<lần chạy>/scenes_manifest.csv` |
| Sentinel-1 GRD IW 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy, SNAP) | Cả năm 2026, ba kỳ như S2. Ghi mã sản phẩm, quỹ đạo |
| Copernicus DEM GLO-30 | Copernicus | Địa hình, Terrain Flattening | |
| Ranh tỉnh | Hồ sơ địa giới Sở NN&MT Điện Biên; tạm thời `docs/data/ranh_tinh.geojson` (OpenStreetMap, dòng dưới) | Toàn bộ; web và GEE dùng chung một tệp | Điện Biên không sáp nhập năm 2025 |
| Ranh 45 xã, phường (từ 01/7/2025) | Sở NN&MT Điện Biên | Thống kê theo xã | Nghị quyết 1661/NQ-UBTVQH15 |
| Ranh tỉnh và 45 xã, phường trên công cụ web (tạm) | OpenStreetMap qua Overture Maps, bản `2026-11-18.0`, `theme=divisions/type=division_area`, lọc `country='VN'`, `region='VN-71'`, `subtype` là `region` (tỉnh, quan hệ OSM r19571197) và `locality` (bỏ một vùng dưới 1 km² gắn nhầm tên "Tả Ló San"); tải 15/12/2026 | Hiển thị khi chọn mẫu (`docs/data/ranh_tinh.geojson`, `docs/data/ranh_xa.geojson`); ranh tỉnh cũng là vùng nghiên cứu trong GEE (`PROVINCE_ASSET`) | ODbL-1.0, ghi công "© OpenStreetMap contributors". Đơn giản hóa 0,00012° (khoảng 13 m; xã dùng `shapely.coverage_simplify` để giữ cạnh chung); tọa độ làm tròn 5 chữ số. Không phải hồ sơ địa giới chính thức, không dùng để tính diện tích pháp lý |
| Dynamic World 2026, ESA WorldCover 2021, JRC GFC2020 subtypes V1, Forest Data Partnership cà phê/cao su 2023 | Danh mục Google Earth Engine | Nhãn tự động A (không làm đầu vào mô hình) | |
| Ảnh nền Esri World Imagery | Esri | Tham khảo khi chọn mẫu | Ngày chụp không phải 2026 |
| Forest Typology (ForTy) 2020 v1.0 | Danh mục GEE `projects/nature-trace/assets/forest_typology/forest_typology_2020_v1_0_collection` (Google; Neumann et al., 2026, bản thảo doi:10.31223/X58R27) | Nhãn tự động A lớp 3, 4, 5, 6 | CC-BY 4.0. 10 m, trạng thái năm 2020; 5 kênh xác suất 0 đến 250, lớp đất khác = 250 trừ tổng. Lớp rừng trồng kém nhất (F1 58,2% theo tác giả); nông lâm kết hợp dưới tán có thể bị gọi là rừng tự nhiên |
| Lô hiện trạng rừng tỉnh Điện Biên | Cơ sở dữ liệu tài nguyên rừng, https://tnr.vnforest.gov.vn/ | Lọc nhãn A lớp 4, 5; mục đích sử dụng rừng cho quy đổi mã đất; đối chiếu diện tích rừng | Dùng bản hiện trạng gần nhất (tính đến 31/12/2025), trước mốc bản đồ một năm. Dữ liệu nhà nước: không đưa lên GitHub, chỉ để ở ổ máy và GEE asset riêng tư. Ghi năm hiện trạng, ngày tải, tên các trường dùng để tạo `db_class`. Ranh lô có thể lệch so với ảnh nên GEE bỏ dải 20 m sát ranh lô |
| Bản đồ lớp phủ IUCN Việt Nam | IUCN Việt Nam | Lọc nhãn A (khi đã có bảng quy đổi chú giải); so sánh với bản đồ 2026 | Ghi năm, độ phân giải, chú giải, vùng phủ và giấy phép khi nhận; bảng quy đổi mã ghi trong `IUCN_FROM`, `IUCN_TO` của script GEE |
