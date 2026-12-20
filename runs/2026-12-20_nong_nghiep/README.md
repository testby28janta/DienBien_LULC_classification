# Sửa nông nghiệp tính dư: bản đồ v7 (20/12/2026)

**Bản đồ cuối v7** = huấn luyện lại (`local/retrain.py`) trên phân đoạn `obia_final`, với nhãn gợi ý lọc bằng đặc trưng phát, đốt theo từng ngày ảnh mùa khô và độ xanh tháng 9-11, thêm 23 mẫu cây bụi bị đốt, rồi lấp vùng mây.

## Vì sao sửa

Bản v6 có 227.800 ha nông nghiệp. Diện tích gieo trồng cây hằng năm cả năm 2024 là 106.360 ha; ước tính từ mẫu C2 là 170.251 ± 28.389 ha (phần không mây).

## Hai phát hiện

1. Ảnh mùa khô trong stack là trung vị của 12/1, 26/3 và 12/4/2026, nên vết phát, đốt nương tháng 3-4 bị ảnh tháng 1 làm loãng. `local/mua_kho_theo_ngay.py` tính đặc trưng theo từng ngày (`NDVI_min`, `BSI_max`, `NBR_min`, `NDVI_last`, `NBR_last`, `dNDVI`, `dNBR`, `NDVI_amp`). Trên 194 mẫu B: nông nghiệp NBR_min trung vị -0,05, NDVI_min 0,27; cây bụi 0,33 và 0,60; rừng 0,40 và 0,65 (`mau_B_dac_trung_theo_ngay.csv`).
2. Thêm điều kiện "có dấu phát, đốt" thì 99% nông nghiệp của bản thử A vẫn đạt, tức dấu hiệu này chưa đủ: đất bỏ hóa, bãi cỏ cũng bị đốt. Xem 40 đối tượng nông nghiệp có dấu đốt nhưng tháng 9-11 NDVI ≥ 0,78 (`xem_mau_xanh_thu.py`, ảnh ở `anh_xem_mau/`, mỗi ô: 12/1, 26/3, 12/4, tháng 9-11): phần lớn có vết cháy nâu tím tháng 4 rồi xanh lại liền thảm bụi, còn nương có trồng thì mùa thu đã gặt, màu vàng nhạt, ranh thửa rõ. 23 đối tượng rõ được thêm làm mẫu cây bụi (`data/samples/mau_B_dot_bo_hoa_2026-12-20.geojson`); 9 mẫu nông nghiệp dốc gán sáng 20/12 chỉ theo mùa khô, mùa thu xanh lại, được đổi sang cây bụi cho nhất quán.

## Luật lọc nhãn gợi ý mới (`local/loc_nhan_a.py --theo-ngay`)

- Nông nghiệp giữ khi có dấu canh tác 2026 (NBR_min < 0,15 hoặc NDVI_min < 0,45; giữ 95% nông nghiệp, 6% bụi và rừng trên mẫu B) và không "xanh lại" (NDVI tháng 9-11 ≥ 0,78 trên dốc ≥ 8°; ruộng đất bằng tháng 9 còn xanh nên miễn). Nhãn gợi ý nông nghiệp từ 174.582 còn 69.290 ha.
- Cây bụi bỏ khi bị đốt (NBR_min < 0,05) mà mùa thu không xanh lại.
- Lớp vẫn do mô hình phân từ ảnh; luật chỉ lọc nhãn lô 2024.

## Thử và chọn (đối tượng, không kể vùng mây)

| Bản | Nông nghiệp | Cây bụi-cỏ | Cây CN | CN dốc > 25° | OA C2 |
| --- | --- | --- | --- | --- | --- |
| v6 | 218.226 | 268.569 | 11.667 | 2.592 | 0,693 |
| A: thêm 8 kênh theo ngày, lọc dấu đốt | 198.584 | 280.283 | 18.032 | 5.214 | 0,688 |
| B: A + luật xanh lại + 23 mẫu bụi đốt | 155.836 | 330.341 | 18.083 | 5.390 | 0,699 |
| C: B, chỉ 4 kênh theo ngày | 153.300 | 331.696 | 17.159 | 5.078 | 0,701 |
| **v7: B, không đưa kênh theo ngày vào mô hình** | **155.998** | **333.818** | **13.775** | **3.796** | **0,707** |

Đưa kênh theo ngày vào mô hình không giúp (OA thấp hơn, cây công nghiệp phình ra trên dốc); tác dụng nằm ở việc lọc nhãn. Bản v7 phân loại bằng phổ và chỉ số của ảnh tổng hợp hai mùa như trước, cộng S1 theo tháng.

## Kết quả v7 (sau lấp vùng mây)

Diện tích (ha, `area_by_class.csv`): đô thị 3.720, nông nghiệp 164.318, cây công nghiệp 14.250, rừng 410.510, cây bụi-cỏ 357.209, mặt nước 4.337, đất khác 785; chưa có lớp 230.

Mẫu C2, Stehman (`stehman_v7.txt`): OA 0,707 ± 0,037. Nông nghiệp UA 0,77 (v6 0,64), PA 0,68 (v6 0,83). Cây bụi-cỏ PA 0,79, UA 0,44. Không điểm C2 nào nằm trong các mẫu mới.

Theo DEM (theo điểm ảnh): nông nghiệp dốc > 25° 37.853 ha (v6 60.872), dốc > 35° 7.706 ha (v6 12.846).

## Còn tồn tại

- Nông nghiệp 164.318 ha vẫn cao hơn diện tích gieo trồng (106.360 ha năm 2024), nhưng trong khoảng ước tính từ mẫu C2. Phần chênh gồm vườn non 2024-2026 (theo định nghĩa lớp xếp vào nông nghiệp) và ngô thu hoạch sớm, mùa thu cỏ mọc lại nên dễ lẫn với bỏ hóa.
- Cây bụi-cỏ 357.209 ha cao gần gấp đôi ước tính từ mẫu (187.860 ± 30.367 ha); rừng thấp hơn (PA 0,71). Phần lớn chỗ dư của cây bụi là rừng thưa.
- Cây công nghiệp trên dốc > 25° tăng lên 4.737 ha (v6 3.423), trên 1.200 m 693 ha (v6 308): bớt nhãn nông nghiệp thì một phần rơi sang lớp 3. Lỗi lẫn với rừng vẫn chưa sửa được ở 10 m.
- Mẫu C2, mẫu B và ngưỡng đều do Claude gán, rút ra; cần người giải đoán độc lập.
