# Nguồn dữ liệu

Ghi mỗi lần tải: nguồn, tham số truy vấn, ngày tải, giấy phép. Ảnh gốc không lưu trong repo. Ngoài ảnh Sentinel và DEM ALOS AW3D30, chỉ dùng nguồn Việt Nam; không dùng sản phẩm phân loại toàn cầu (Dynamic World, WorldCover, Esri LULC, Hansen, JRC). Từ 18/12/2026 dùng ảnh S2 L2A đã xử lý sẵn của bộ Kaggle KVNC (thay quy tắc cũ chỉ dùng L1C).

| Dữ liệu | Nguồn | Dùng ở bước | Ghi chú |
| --- | --- | --- | --- |
| Sentinel-2 L2A, 9 cảnh 22/9 đến 28/11/2026, 10 m, 13 kênh gồm SCL | Kaggle `hanhtmnguyen/kvnc-satellite-imagery-clean-2026`, thư mục `sentinel_2/` (CC0; ảnh gốc Copernicus) | Tổ hợp đặc trưng (máy) | Đã cắt theo vùng nghiên cứu; chép `metadata_manifest.csv`, `cloud_check_report.csv` vào `runs/<lần chạy>/`; phản xạ (DN - 1000) / 10000 |
| Sentinel-1 RTC gamma0 (VV, VH), 10 m: hướng lên quỹ đạo 26, 17 ngày 06/6 đến 10/12/2026; hướng xuống quỹ đạo 164 và 62, 33 cảnh 04/6 đến 13/12/2026 | Kaggle `hanhtmnguyen/kvnc-sentinel-1-asc26-2026` và thư mục `sentinel_1/` của bộ clean (CC0; ảnh gốc Copernicus) | Tổ hợp đặc trưng (máy) | Đã hiệu chỉnh địa hình (RTC), tuyến tính, nodata 0; không gộp hai hướng bay |
| ALOS World 3D 30 m (AW3D30) v4.1, kênh DSM, 6 ô N20 đến N22, E102 đến E103 | JAXA EORC (đăng ký tài khoản miễn phí), hoặc GEE `JAXA/ALOS/AW3D30/V4_1` | Đặc trưng địa hình (elev, slope, northness, eastness) | Mô hình bề mặt, gồm tán cây và nhà; ghi phiên bản từng ô |
| Ranh tỉnh | WFS `rg_vn_2025:rg_vn_tinh` của tnr.vnforest.gov.vn (matinh = 13); đối chiếu hồ sơ Sở NN&MT Điện Biên khi nộp | Toàn bộ | Điện Biên không sáp nhập năm 2025 |
| Ranh 45 xã, phường (từ 01/7/2025) | WFS `rg_vn_2025:rg_vn_xa` của tnr.vnforest.gov.vn (matinh = 13); đối chiếu hồ sơ Sở NN&MT Điện Biên khi nộp | Thống kê theo xã; 3 phường làm ranh đô thị cho lớp cây xanh đô thị | Nghị quyết 1661/NQ-UBTVQH15; tải bằng `local/tai_du_lieu_rung.py --chi-ranh` |
| Lô rừng 2024 (khoảng 225.652 lô: maldlr/ldlr, nggocr, malr3, mgo, chủ rừng, xã mới) | WFS `F4_DBR_2024:dienbien` qua https://tnr.vnforest.gov.vn/gs/wfs (Hệ thống chia sẻ thông tin ngành Lâm nghiệp, Cục Lâm nghiệp và Kiểm lâm) | Nhãn Forest-shrub, Agriculture, Water surface, Other land (`lop_goi_y`) | `local/tai_du_lieu_rung.py`; dữ liệu năm 2024, cần kiểm lại trên ảnh 2026; không đăng lại toàn bộ khi chưa được phép |
| Hiện trạng rừng 2025 của tỉnh; kiểm kê đất đai 2024 (Quyết định 456/QĐ-BNNMT) | Sở NN&MT Điện Biên, Bộ NN&MT | Đối chiếu diện tích | Số liệu, không phải lớp bản đồ |
| Ảnh nền Esri World Imagery | Esri | Chỉ để nhìn khi chọn mẫu, không dùng làm dữ liệu | Ngày chụp không phải 2026; có thể tắt |
