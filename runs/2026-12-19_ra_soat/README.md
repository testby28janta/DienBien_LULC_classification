# Rà soát toàn bộ và bản đồ cuối v5 (19–20/12/2026)

> Bản v5 đã được thay bằng v6 (20/12/2026), xem `runs/2026-12-20_sua_doc/`.

**Bản đồ cuối v5** = bản v4 (`local/retrain.py`, `runs/2026-12-19_cay_cn_loai_rung/`) + lấp vùng mây (`local/lap_vung_may.py`).

## Lấp vùng mây

57.593 ha (6% tỉnh) không có quan sát S2 hợp lệ nào trong 22/9–28/11/2026 nên không được phân đoạn ở bản v4. `lap_vung_may.py` phân đoạn riêng các vùng này (SLIC 1 ha trên S2 mùa khô và S1 hướng lên), rồi phân loại bằng Random Forest học từ các đối tượng có nhãn của v4 nhưng chỉ dùng 70 đặc trưng có ở vùng mây (S2 mùa khô, S1 hướng lên, địa hình, hình dạng). Kiểm định khối macro-F1 0,838 ± 0,036 (`metrics_lap_vung_may.json`). 71.528 đối tượng; đã lấp: nông nghiệp 9.793, cây công nghiệp 210, rừng 25.759, cây bụi-cỏ 21.523, đô thị 20, mặt nước 43, đất khác 17 ha. Còn 230 ha trong ranh tỉnh không có lớp (không có cả ảnh mùa khô).

## Diện tích bản đồ v5 trong ranh tỉnh (`area_by_class.csv`)

Đô thị 4.530; nông nghiệp 335.049; cây công nghiệp 10.892; rừng 407.225; cây bụi-cỏ 191.498; mặt nước 4.570; đất khác 1.365 ha.

## Độ chính xác

`stehman_v4.txt` (ước lượng Stehman 2014, mẫu C2 rút theo bản đồ obia_final): OA 0,660 ± 0,038. Bản v5 cho cùng kết quả vì không điểm C2 nào nằm trong vùng mây. Vùng mây chưa có mẫu tham chiếu riêng; độ chính xác ở đó chỉ có kiểm định chéo trên nhãn huấn luyện.

## Đã sửa khi rà soát

- `tai_du_lieu_rung.py`: lô có `sldlr` = C.su nhận lớp 3 (trước chỉ làm tay trong thư mục làm việc).
- `s1_theo_thang.py` vào `local/` (trước nằm trong `runs/`), chạy lại ra raster giống hệt.
- `python/olofsson.py`: thêm `stehman()` để đánh giá bản đồ mới bằng mẫu cũ, có kiểm thử so với Olofsson.
- README: nguồn nhãn lớp 3 và 4, ảnh mùa khô, tên lớp web, các bước 6b, 7, vùng không có lớp; DATA_SOURCES: loài cây trồng của lô, kênh S1 theo tháng, số liệu báo chí, ảnh Esri.
- Thêm `local/lap_vung_may.py` và kiểm thử.
