# Đánh giá bản đồ cuối (19/12/2026), mẫu C2 do Claude gán mù

Bản đồ: `lulc_obia_2026.tif` (máy cloud, không lên GitHub), lớp web `docs/tiles/lulc_2026_cuoi`.
Huấn luyện: nhãn lô rừng đã lọc theo ảnh mùa khô 2026 (`local/loc_nhan_a.py`) + mẫu B Claude duyệt (521 đa giác).
Mô hình: GEOBIA (SLIC 1 ha, compactness 0,5, đối tượng cha 4×), Random Forest 300 cây, kiểm định chéo khối 5 km: macro-F1 0,86 ± 0,06 (`metrics.json`).

## Mẫu C2

- 840 điểm ngẫu nhiên phân tầng theo lớp bản đồ, seed 2026: {1:100, 2:150, 3:80, 4:180, 5:150, 6:80, 7:100}.
- Gán mù: tệp gán chỉ có id xáo trộn (C001…), không có lớp bản đồ; khóa nối sau khi gán xong.
- Mỗi điểm: ô 3×3 điểm ảnh (30 m), lấy lớp chiếm đa số. Nhìn S2 mùa mưa màu thật, mùa khô màu thật, NIR-SWIR-Red mùa mưa, kèm giá trị chỉ số in sẵn (`chipsC2.py`).
- Độ tin cậy: 3 rõ, 2 khá chắc, 1 đoán (437 điểm, 52%).
- Không dùng mẫu C2 (cũng như mẫu C đợt 1) để huấn luyện.

## Kết quả (Olofsson et al. 2014)

`olofsson.txt`: OA 0,664 ± 0,036 (đợt trước 0,634 ± 0,038).
`ma_tran_nham_lan.txt`: ma trận và tỷ lệ khớp theo độ tin cậy (conf 3: 0,95; conf 2: 0,72; conf 1: 0,44).
`chi_so_theo_lop.txt`, `mau_C2_chi_so.csv`: giá trị chỉ số theo nhãn tham chiếu.

## Giới hạn

- Người gán là Claude, cũng là người duyệt mẫu B và đặt ngưỡng: không độc lập; cần người giải đoán và điểm thực địa cho số liệu chính thức.
- Ảnh 10 m: không thấy hàng cà phê, mắc ca; Claude không gán điểm nào là cây công nghiệp, nên UA lớp 3 bằng 0 và diện tích hiệu chỉnh 0 phản ánh cả giới hạn của người gán.
- Ranh rừng / cây bụi-cỏ / nương bỏ hóa trên ảnh 10 m không rõ; phần lớn nhãn độ tin cậy 1 nằm ở các lớp này.
- Lọc riêng nhãn tin cậy ≥ 2 rồi tính lại không phải ước lượng hợp lệ (độ tin cậy phụ thuộc lớp), nên không báo cáo.
