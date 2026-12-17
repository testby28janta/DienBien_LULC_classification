# Nguồn dữ liệu

Ghi mỗi lần tải: nguồn, tham số truy vấn, ngày tải, giấy phép. Ảnh gốc không lưu trong repo.

| Dữ liệu | Nguồn | Dùng ở bước | Ghi chú |
| --- | --- | --- | --- |
| Sentinel-2 L1C 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy) | Ghi mã sản phẩm, processing baseline, RADIO_ADD_OFFSET, QUANTIFICATION_VALUE vào `runs/<lần chạy>/scenes_manifest.csv` |
| Sentinel-1 GRD IW 2026 | Copernicus Data Space Ecosystem | Tổ hợp đặc trưng (máy, SNAP) | Ghi mã sản phẩm, quỹ đạo |
| Copernicus DEM GLO-30 | Copernicus | Địa hình, Terrain Flattening | |
| Ranh tỉnh | Hồ sơ địa giới Sở NN&MT Điện Biên; tạm thời geoBoundaries ADM1 (`WM/geoLab/geoBoundaries/600/ADM1`) | Toàn bộ | Điện Biên không sáp nhập năm 2025 |
| Ranh 45 xã, phường (từ 01/7/2025) | WFS `rg_vn_2025:rg_vn_xa` của tnr.vnforest.gov.vn (matinh = 13); đối chiếu hồ sơ Sở NN&MT Điện Biên khi nộp | Thống kê theo xã | Nghị quyết 1661/NQ-UBTVQH15; tải bằng `local/tai_du_lieu_rung.py --chi-ranh` |
| Lô rừng 2024 (khoảng 225.652 lô: maldlr/ldlr, nggocr, malr3, mgo, chủ rừng, xã mới) | WFS `F4_DBR_2024:dienbien` qua https://tnr.vnforest.gov.vn/gs/wfs (Hệ thống chia sẻ thông tin ngành Lâm nghiệp, Cục Lâm nghiệp và Kiểm lâm) | Nhãn rừng tự nhiên, rừng trồng, cây tái sinh, mặt nước; gán RDD/RPH/RSX theo malr3 | `local/tai_du_lieu_rung.py`; dữ liệu năm 2024, cần kiểm lại trên ảnh 2026; không đăng lại toàn bộ khi chưa được phép |
| Dynamic World 2026, ESA WorldCover 2021, JRC GFC2020 subtypes V1, Forest Data Partnership cà phê/cao su 2023 | Danh mục Google Earth Engine | Nhãn tự động A (không làm đầu vào mô hình) | |
| Ảnh nền Esri World Imagery | Esri | Tham khảo khi chọn mẫu | Ngày chụp không phải 2026 |
