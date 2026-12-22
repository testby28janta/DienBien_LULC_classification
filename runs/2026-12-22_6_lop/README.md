# Bản đồ 6 lớp Điện Biên 2026 (22/12/2026)

Người dùng đổi sơ đồ sang 6 lớp: 1 HDB, 2 LDB, 3 FRS, 4 AGRL, 5 WS, 6 OL. FRS gồm rừng, cây bụi và đất bỏ hóa. AGRL gồm đất canh tác trong năm 2026 và cây lâu năm (cà phê, mắc ca, cao su, chè, cây ăn quả). HDB là nơi mặt xây dựng chiếm từ 50 % ô 100 m.

## Cách làm

1. `local/dac_trung_thoi_gian.py`: lọc mây lại (SCL, phép thử HOT, so với ảnh 12/4 không mây), Sentinel-2 theo thời điểm, Sentinel-1 theo tháng, 1.446.635 đối tượng khoảng 0,5 ha.
2. 305 điểm kiểm tra D, phân tầng theo bản đồ người dùng và v9. Claude gán mù rồi khóa ở commit `69f65e80`, trước khi có mẫu huấn luyện.
3. Mẫu huấn luyện mới: 430 mẫu H và 102 mẫu H2 (chỗ mô hình phân vân), cách điểm D trên 500 m. Không dùng mẫu cũ và nhãn lô rừng.
4. `local/phan_loai_6_lop.py`: Extra Trees; mô hình, đặc trưng, ngưỡng chọn bằng kiểm định chéo khối 5 km trên H (OA có trọng số 0,949).
5. Khóa bản đồ (sha256 của mảng `4f97e1e2fef947f6`), sau đó mới tính trên D, một lần.

## Kết quả trên D

| Bản đồ | OA ± CI 95 % |
| --- | --- |
| Bản mới | 0,938 ± 0,033 |
| Bản 6 lớp người dùng gửi | 0,821 ± 0,036 |
| v9 gộp về cùng sơ đồ, xây dựng để một lớp | 0,830 ± 0,036 |

UA, PA và diện tích hiệu chỉnh: `dien_tich_6_lop.csv`, `do_chinh_xac_D.csv`.

## Giới hạn

- Claude gán cả mẫu huấn luyện và mẫu kiểm tra, cùng một khóa giải đoán. OA vì vậy đo mức khớp với cách đọc ảnh đó, không phải kiểm chứng độc lập. 84 trong 305 điểm D có độ chắc thấp.
- Khóa giải đoán coi đất dốc trống hoặc vừa đốt ngày 12/4 có ranh thửa là đất canh tác 2026. Đồi cỏ khô hoặc cháy cỏ có thể bị tính vào AGRL.
- AGRL 248.234 ha (hiệu chỉnh 235.267 ± 34.665) cao hơn khoảng 140.000 ha đất canh tác mà Claude ước từ số liệu thống kê. Không chỉnh mô hình theo con số này.
- LDB vẽ thừa: UA 0,55 ± 0,37; 19.035 ha so với 8.169 ± 5.348 ha hiệu chỉnh.
- Cỏ trong sân bay Điện Biên bị xếp vào AGRL. OL ít mẫu nên sai số lớn.
