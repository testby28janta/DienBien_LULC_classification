# Tách cây công nghiệp khỏi lớp Hỗn giao (20/12/2026)

**Kết luận: chưa tách được cây CN theo vị trí ở độ phân giải 10 m.** Lấy thêm mẫu rồi huấn luyện lại thì cây CN chỉ tăng 507 ha và độ chính xác không đổi, nên không dùng bản huấn luyện lại. Thay vào đó, đã đo được thành phần thật của lớp Hỗn giao bằng mẫu ngẫu nhiên.

## Cách làm

1. **Vòng 1, mẫu ngẫu nhiên** (`rut_diem.py`):
   - Rút 16 điểm cho mỗi nhóm E (Cây CN/Rừng), F (Cây CN trên dốc/cao), G (Cây CN/Bụi).
   - Trộn thứ tự để khi gán không biết điểm thuộc nhóm nào.
2. **Vòng 2, mẫu có chủ đích** (`rut_diem_vong2.py`), chỉ dùng để huấn luyện:
   - 36 điểm ở vùng hợp với cà phê, mắc ca: cao 600-1300 m, dốc < 25°, cách khu dân cư < 1,5 km, trên đất v8 gọi là Rừng, Bụi hoặc Hỗn giao.
   - Thêm 12 điểm ngẫu nhiên trong nhóm C (Rừng/Bụi).
3. **Gán nhãn bằng mắt**, không biết lớp của bản đồ:
   - Trang `docs/duyet/` hiển thị ảnh Esri World Imagery ở mức phóng 18, vòng tròn 30 m (năm chụp không rõ).
   - Tờ ảnh S2 2026 (`chip_s2.py`) cho cùng điểm: tháng 9-11, mùa khô, và tổ hợp NIR-SWIR.
   - Kết quả: `nhan_mu*.csv`.
   - Dấu hiệu cây CN: tán mịn đều có hàng cây hoặc đường lô thẳng, S2 2026 tán khép.
   - Vườn cây con chưa khép tán xếp Nông nghiệp. Vườn quanh nhà ghi riêng (V).

## Thành phần lớp Hỗn giao

Ước lượng phân tầng (`uoc_luong_thanh_phan.py`, `thanh_phan_hon_giao.csv`), trên 47.222 ha đã lấy mẫu:

| Lớp thật | Diện tích (ha) | CI 95% (ha) |
| --- | --- | --- |
| Rừng | 24.726 | ± 7.066 |
| Cây bụi-cỏ | 12.296 | ± 7.087 |
| Cây CN | 4.246 | ± 2.860 |
| Vườn nhà | 2.988 | ± 2.629 |
| Nông nghiệp | 1.247 | ± 1.160 |
| Đô thị | 1.099 | ± 1.662 |
| Mặt nước | 310 | ± 608 |
| Không rõ | 310 | ± 608 |

Theo từng nhóm:
- Nhóm **E, F, G**: cây CN chiếm 3/16 điểm ở mỗi nhóm.
- Nhóm **C**: 9/12 điểm là rừng, 3/12 là cây bụi, không có cây CN.
- Vòng 2: chỉ 2/36 điểm là cây CN đã khép tán. Hai điểm thấy vườn trồng theo hàng trên ảnh Esri nhưng ảnh S2 2026 cho thấy cây còn non hoặc mới phát.

## Thử huấn luyện lại (không dùng)

Thêm 85 mẫu B (`data/samples/mau_B_hon_giao_2026-12-20.geojson`; lớp 4: 39, lớp 5: 25, lớp 3: 11, lớp 2: 6, lớp 1: 3, lớp 6: 1), rồi chạy lại toàn bộ chuỗi với cùng quyết định nhóm (thêm cặp nhỏ mới 36 = NN/Mặt nước → Hỗn giao):

- Chạy lại lệnh cũ không thêm mẫu cho ra đúng diện tích v7, nên khác biệt dưới đây là do mẫu mới.
- Cây CN: 5.442 ha (v8: 4.935).
- Hỗn giao: 56.223 ha (v8: 50.184).
- OA phần 7 lớp: 0,700 ± 0,038 (v8: 0,704). Xem `stehman_v9_thu.txt` và `metrics_v9_thu.json`.

Thay đổi nằm trong sai số, nên không dùng bản này. Sau đó người dùng chọn chuyển nhóm C sang Rừng: bản chốt v9 (`runs/2026-12-20_v9_chot/`).

## Hệ quả cho số liệu

**Ước tính cây CN đã khép tán:**
- Phần v8 đã gán chắc là cây CN: 4.935 ha. Độ chính xác người dùng (UA) chưa đo được; lần xem ảnh trước ước 0,48–0,70, tức khoảng 2.400–3.500 ha đúng.
- Cộng phần nằm trong Hỗn giao (≈ 4.200 ha) thì tổng ≈ 6.600–7.700 ha.
- Nếu tính cả vườn nhà, cộng thêm khoảng 3.000 ha.

**Rừng:** cộng phần rừng ước trong Hỗn giao (≈ 24.700 ha) vào rừng v8 (382.783 ha) được ≈ 407.500 ha. Con số này vẫn thấp hơn số liệu chính thức (426.000–434.648 ha).

## Giới hạn

- Nhãn do Claude gán bằng mắt. Ảnh Esri không rõ năm, có nơi khác hẳn ảnh S2 2026.
- Mỗi nhóm chỉ 12–16 điểm, nên khoảng tin cậy rộng.
- Ở 10 m, cà phê và mắc ca đã khép tán có phổ gần như rừng tái sinh. Muốn tách theo vị trí cần bản đồ vùng trồng của Sở NN&MT, hoặc ảnh phân giải cao có năm chụp rõ.
