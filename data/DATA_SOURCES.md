# Nguồn dữ liệu

Ghi mỗi lần tải: nguồn, tham số truy vấn, ngày tải, giấy phép. Ảnh gốc không lưu trong repo.

| Dữ liệu | Nguồn | Dùng ở bước | Ghi chú |
| --- | --- | --- | --- |
| Sentinel-2 L1C 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy) | Ghi mã sản phẩm, processing baseline, RADIO_ADD_OFFSET, QUANTIFICATION_VALUE vào `runs/<lần chạy>/scenes_manifest.csv` |
| Sentinel-1 GRD IW 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy, SNAP) | Ghi mã sản phẩm, quỹ đạo |
| Copernicus DEM GLO-30 | Copernicus | Địa hình, Terrain Flattening | |
| Ranh tỉnh | Hồ sơ địa giới Sở NN&MT Điện Biên; tạm thời `docs/data/ranh_tinh.geojson` (OpenStreetMap, dòng dưới) | Toàn bộ; web và GEE dùng chung một tệp | Điện Biên không sáp nhập năm 2025 |
| Ranh 45 xã, phường (từ 01/7/2025) | Sở NN&MT Điện Biên | Thống kê theo xã | Nghị quyết 1661/NQ-UBTVQH15 |
| Ranh tỉnh và 45 xã, phường trên công cụ web (tạm) | OpenStreetMap qua Overture Maps, bản `2026-11-18.0`, `theme=divisions/type=division_area`, lọc `country='VN'`, `region='VN-71'`, `subtype` là `region` (tỉnh, quan hệ OSM r19571197) và `locality` (bỏ một vùng dưới 1 km² gắn nhầm tên "Tả Ló San"); tải 15/12/2026 | Hiển thị khi chọn mẫu (`docs/data/ranh_tinh.geojson`, `docs/data/ranh_xa.geojson`); ranh tỉnh cũng là vùng nghiên cứu trong GEE (`PROVINCE_ASSET`) | ODbL-1.0, ghi công "© OpenStreetMap contributors". Đơn giản hóa 0,00012° (khoảng 13 m; xã dùng `shapely.coverage_simplify` để giữ cạnh chung); tọa độ làm tròn 5 chữ số. Không phải hồ sơ địa giới chính thức, không dùng để tính diện tích pháp lý |
| Dynamic World 2026, ESA WorldCover 2021, JRC GFC2020 subtypes V1, Forest Data Partnership cà phê/cao su 2023 | Danh mục Google Earth Engine | Nhãn tự động A (không làm đầu vào mô hình) | |
| Ảnh nền Esri World Imagery | Esri | Tham khảo khi chọn mẫu | Ngày chụp không phải 2026 |
