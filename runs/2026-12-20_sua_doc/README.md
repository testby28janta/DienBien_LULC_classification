# Sửa lỗi theo độ dốc: bản đồ v6 (20/12/2026)

> Bản v6 đã được thay bằng v7 (20/12/2026), xem `runs/2026-12-20_nong_nghiep/`.

**Bản đồ cuối v6** = huấn luyện lại (`local/retrain.py`) trên phân đoạn `obia_final` với nhãn gợi ý nông nghiệp lọc chặt hơn và 60 mẫu B mới, rồi lấp vùng mây (`local/lap_vung_may.py`).

## Vì sao sửa

Chồng bản đồ v5 lên DEM ALOS cho thấy 106.579 ha nông nghiệp trên dốc > 25° (26.431 ha trên 35°) và 31% cây công nghiệp (3.392 ha) trên dốc > 25°.

## Xem mẫu bằng mắt

`xem_mau_doc.py` rút ngẫu nhiên hai đợt đối tượng khả nghi của bản đồ v4 (đợt 1 seed 20261220, đợt 2 seed 20261221): 80 đối tượng nông nghiệp dốc > 30° và 60 đối tượng cây công nghiệp dốc > 25°. Ảnh ở `anh_xem_mau/` (mỗi ô: S2 mùa khô RGB, S2 mùa mưa RGB, mùa khô NIR-SWIR-Red). Claude gán nhãn; ô mây, mù hoặc lẫn thì bỏ.

- Nông nghiệp dốc > 30°: 44 đối tượng gán được, 22 nương thật, 10 cây bụi, 12 rừng.
- Cây công nghiệp dốc > 25°: 16 là rừng tự nhiên (phần lớn trên 800 m), khoảng 3 có tán đều kiểu vườn cao su; phần còn lại không phân biệt được ở 10 m.

60 đối tượng gán được (22 nông nghiệp, 10 cây bụi, 28 rừng) ở `data/samples/mau_B_sua_doc_2026-12-20.geojson`. Không điểm C2 nào nằm trong 60 đối tượng này.

## Thử và chọn

| Bản (đối tượng, không kể vùng mây) | Nông nghiệp | NN dốc > 25° | Cây CN | CN dốc > 25° | OA C2 |
| --- | --- | --- | --- | --- | --- |
| v4 | 325.256 | 89.133 | 10.682 | 2.793 | 0,660 |
| + 60 mẫu B | 324.512 | 89.103 | 11.485 | 3.129 | 0,662 |
| + 60 mẫu B, trọng số B = 5 | 318.954 | 86.199 | 15.390 | 5.189 | 0,670 |
| **+ 60 mẫu B, lọc nhãn nông nghiệp (v6)** | **218.226** | **46.737** | **11.667** | **2.592** | **0,693** |

Thêm mẫu gần như không đổi gì vì nhãn huấn luyện nông nghiệp chủ yếu là nhãn gợi ý từ lô 2024 (hơn 2.000 đối tượng). Trên 44 đối tượng đã xem, nương thật có NDVI mùa khô trung vị 0,45 (tối đa 0,68), BSI 0,13; cây bụi và rừng bị gọi nhầm có NDVI 0,69 đến 0,71, BSI âm. NDVI mùa khô 0,63 tách đúng 86%. `local/loc_nhan_a.py` nay chỉ giữ nhãn gợi ý nông nghiệp ở nơi NDVI mùa khô < 0,63 hoặc BSI mùa khô ≥ 0 (trước: chỉ bỏ nơi giống rừng, NDVI ≥ 0,70 và BSI < -0,15); nhãn gợi ý nông nghiệp từ 174.582 còn 140.747 ha. Lớp vẫn do mô hình phân từ ảnh. Trọng số mẫu B (`--b-weight`, mặc định 1) không dùng cho bản cuối vì làm lớp cây công nghiệp phình ra.

## Kết quả v6 (sau lấp vùng mây)

Diện tích (ha): đô thị 4.300, nông nghiệp 227.800, cây công nghiệp 12.055, rừng 415.257, cây bụi-cỏ 289.793, mặt nước 4.616, đất khác 1.308; chưa có lớp 230 (`area_by_class.csv`, `metrics_lap_vung_may.json`).

Mẫu C2, ước lượng Stehman (`stehman_v6.txt`): OA 0,693 ± 0,038 (v5: 0,660 ± 0,038). Nông nghiệp UA 0,64 (v5 0,48), PA 0,83; cây bụi-cỏ PA 0,60 (v5 0,39), UA 0,42. Mẫu C2 và các mẫu sửa đều do Claude gán; ngưỡng lọc rút ra từ mẫu do chính Claude gán, nên mức cải thiện cần người giải đoán độc lập kiểm lại.

Theo DEM (`dien_tich_theo_do_doc.csv`, `dien_tich_theo_do_cao.csv`, theo điểm ảnh): nông nghiệp dốc > 25° còn 60.872 ha (v5 106.579), dốc > 35° còn 12.846 ha (v5 26.431).

## Còn tồn tại

- Cây công nghiệp trên dốc > 25° vẫn 3.423 ha (28%), trên 1.200 m 308 ha. Ở 10 m không tách được vườn khép tán với rừng; cần xem ảnh độ phân giải cao (Esri) hoặc thực địa để có mẫu sửa đủ nhiều.
- Diện tích cây bụi-cỏ (289.793 ha) cao hơn ước tính từ mẫu C2 (187.860 ± 30.367 ha trên phần không mây); nông nghiệp (227.800) vẫn cao hơn ước tính (170.251 ± 28.389).
- Mặt nước trên dốc lớn là mặt hồ thủy điện sông Đà mà DEM còn ghi sườn thung lũng cũ, không phải lỗi bản đồ.
