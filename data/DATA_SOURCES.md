# Nguồn dữ liệu

Ghi mỗi lần tải: nguồn, tham số truy vấn, ngày tải, giấy phép. Ảnh gốc không lưu trong repo.

| Dữ liệu | Nguồn | Dùng ở bước | Ghi chú |
| --- | --- | --- | --- |
| Sentinel-2 L1C 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy) | Ghi mã sản phẩm, processing baseline, RADIO_ADD_OFFSET, QUANTIFICATION_VALUE vào `runs/<lần chạy>/scenes_manifest.csv` |
| Sentinel-1 GRD IW 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy, SNAP) | Ghi mã sản phẩm, quỹ đạo |
| Copernicus DEM GLO-30 | Copernicus | Địa hình, Terrain Flattening | |
| Ranh tỉnh | Hồ sơ địa giới Sở NN&MT Điện Biên; tạm thời geoBoundaries ADM1 (`WM/geoLab/geoBoundaries/600/ADM1`) | Toàn bộ | Điện Biên không sáp nhập năm 2025 |
| Ranh 45 xã, phường (từ 01/7/2025) | Sở NN&MT Điện Biên | Thống kê theo xã | Nghị quyết 1661/NQ-UBTVQH15 |
| Dynamic World 2026, ESA WorldCover 2021, JRC GFC2020 subtypes V1, Forest Data Partnership cà phê/cao su 2023 | Danh mục Google Earth Engine | Nhãn tự động A (không làm đầu vào mô hình) | |
| Ảnh nền Esri World Imagery | Esri | Tham khảo khi chọn mẫu | Ngày chụp không phải 2026 |
