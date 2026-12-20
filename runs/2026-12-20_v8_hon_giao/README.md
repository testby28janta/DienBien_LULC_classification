# Bản đồ v8: tách vùng chưa chắc chắn, thêm lớp Hỗn giao (20/12/2026)

Bản đồ v7 có hai loại vùng chưa chắc chắn, tổng **224.042 ha (23% tỉnh)**:

- **Vùng mô hình phân vân**: chênh xác suất giữa lớp thứ nhất và lớp thứ hai của Random Forest dưới 0,20 (`tin_cay.tif`).
- **Vùng mà luật trên ảnh không khớp với lớp mô hình gán**: xem nhóm A, B, F.

Các vùng này được chia thành nhóm (`local/chua_chac_chan.py`; `nhom.csv`, ảnh `vung_chua_chac_chan_v7.png` gửi người dùng). **Người dùng quyết định** lớp cho từng nhóm như sau (`local/ap_nhom.py`):

| Nhóm | Mã | Diện tích (ha) | Quyết định |
| --- | --- | --- | --- |
| A Cây bụi xanh quanh năm (NDVI mùa khô ≥ 0,64, tháng 9-11 ≥ 0,82) | 3 | 93.386 | Cây bụi-cỏ |
| B Đốt mùa khô, tháng 9-11 xanh lại, dốc ≥ 8° | 1 | 59.508 | Cây bụi-cỏ |
| D Phân vân Nông nghiệp / Bụi | 35 | 20.964 | Cây bụi-cỏ |
| C Phân vân Rừng / Bụi | 55 | 24.578 | Hỗn giao |
| E Phân vân Cây CN / Rừng | 44 | 12.626 | Hỗn giao |
| F Cây CN trên dốc > 25° hoặc cao > 1.200 m | 2 | 5.054 | Hỗn giao |
| G Phân vân Cây CN / Bụi | 45 | 4.964 | Hỗn giao |
| H Nhóm nhỏ (ĐT/NN, NN/CN, NN/Đất khác, khác) | 22, 33, 37, 99 | 2.962 | Hỗn giao |

**Lý do chính của người dùng:** bám theo số liệu thống kê. Nếu xếp nhóm A vào Rừng thì tổng rừng ≈ 513.000 ha, cao hơn số liệu kiểm kê 2025 (434.648 ha) 18%.

## Kết quả (`area_by_class.csv`, ha)

| Lớp | v8 | v7 | Số liệu thống kê |
| --- | --- | --- | --- |
| Đô thị | 3.116 | 3.720 | |
| Nông nghiệp | 136.542 | 164.318 | Diện tích gieo trồng cây hằng năm 2024: 106.360 |
| Cây CN | 4.935 | 14.250 | Cây lâu năm 9 tháng 2026: 48.921 (≈ 26.800 đã khép tán) |
| Rừng | 382.783 | 410.510 | Rừng 2025: 434.648 |
| Cây bụi-cỏ | 372.905 | 357.209 | |
| Mặt nước | 4.130 | 4.337 | |
| Đất khác | 533 | 785 | |
| Hỗn giao | 50.184 | | |

- **Rừng + Hỗn giao** = 432.967 ha, sát số liệu rừng 2025.

### Mẫu C2 (`stehman_v8.txt`, ước lượng Stehman)

- **OA phần 7 lớp** (bỏ Hỗn giao): 0,704 ± 0,038, n = 728.
- **OA cả bản đồ**: 0,671 ± 0,039. Hỗn giao bị tính là sai vì mẫu C2 không có lớp này.
- **Trong Hỗn giao**, theo nhãn C2 (112 điểm), diện tích ước lượng gồm:
  - rừng 24.125 ha
  - cây bụi 11.148 ha
  - nông nghiệp 4.675 ha
  - đô thị 963 ha
  - mặt nước 605 ha
  - đất khác 190 ha

  Như vậy lớp này đúng là vùng hỗn hợp.

### Theo độ dốc (`dien_tich_theo_do_doc.csv`)

| Lớp | Dốc > 25° (ha) | v7 (ha) |
| --- | --- | --- |
| Nông nghiệp | 29.487 | 37.853 |
| Cây CN | 3 | 4.737 |

## Giới hạn

- **Nhóm A, B, D trái với mẫu C2**:
  - Nhóm A: 51/61 điểm C2 là rừng.
  - Nhóm B: 17/40 điểm C2 là nông nghiệp.
  - Nhóm D: 6/10 điểm C2 là nông nghiệp.

  Vì vậy PA rừng còn 0,675 và UA cây bụi 0,432. Quyết định ở đây theo số liệu thống kê, không theo mẫu. Mẫu C2 cũng do Claude gán, chưa có người giải đoán độc lập.
- **Cây CN chỉ còn 4.935 ha**, thấp hơn nhiều so với ≈ 26.800 ha cây lâu năm đã khép tán theo thống kê. Phần còn lại nằm trong Hỗn giao (nhóm E, F, G) hoặc chưa tách được khỏi rừng, cây bụi ở độ phân giải 10 m.
- **Nhóm H** (2.962 ha) phần lớn v7 đã gán đúng theo mẫu C2 (đô thị, nông nghiệp, mặt nước), nhưng vẫn được đưa vào Hỗn giao theo lựa chọn của người dùng.
- **Lớp 8 trên bản đồ v8 là Hỗn giao**, không phải lớp rừng con 8 của `retrain.py`. Hai lớp chỉ trùng mã số.
