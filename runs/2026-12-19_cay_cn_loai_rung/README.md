# Xem lại lớp cây công nghiệp và thử chia lớp rừng (19/12/2026)

Chạy bằng `local/retrain.py` trên phân đoạn của `obia_final` (873.059 đối tượng, không phân đoạn lại).

## Cây công nghiệp

Số liệu tỉnh 2026 (báo Nông nghiệp và Môi trường, Nhân Dân, Tạp chí Công Thương): cà phê ~10.859 ha (~2.500 ha mới trồng 2026), mắc ca ~13.861 ha (~1.500 ha mới), cao su > 5.000 ha (Công ty CP Cao su Điện Biên quản lý ~3.718 ha ở 10 xã, phường), chè 634 ha. Mắc ca cho thu hoạch ~3.000 ha (4/2025). Lớp 3 chỉ tính vườn đã khép tán, nên diện tích kỳ vọng nhỏ hơn tổng các số trên.

Nguyên nhân bản đồ cũ chỉ ra 860 ha: vườn mắc ca Tuần Giáo (hàng cây theo đường đồng mức trên ảnh Esri) nằm trên lô dữ liệu rừng 2024 ghi DT1 (đất trống), đến 2026 khép tán (NDVI 0,87/0,77) nên mô hình xếp vào rừng.

Đã làm:
- 7 đa giác mẫu B lớp 3 ở Tuần Giáo (`data/samples/mau_B_cay_cn_2026-12-19.geojson`, `da_giac_xem_anh_esri.csv`), chỉ lấy nơi ảnh S2 2026 cho thấy tán đã khép. Đa giác T05–T07, T11 bỏ vì năm 2026 còn đất trống hoặc mây.
- Kênh radar Sentinel-1 theo tháng (`dvh.py` → `s1_vh_mua_kho.tif`): VH tháng 1, VH tháng 2, VH tháng 2 trừ tháng 5 (cao su rụng lá tháng 2). Kênh này không nổi lên trong 20 đặc trưng quan trọng nhất.

Kết quả bản đồ 7 lớp mới (`metrics_7lop_v2.json`): lớp 3 = 2.302 ha (trước 860 ha), tập trung ở Tuần Giáo 573, Chiềng Sinh 433, Mường Ảng 306, Búng Lao 153, Nà Tấu 139 ha. Đây là các xã báo chí nêu là vùng cà phê, mắc ca; Chiềng Sinh không có mẫu huấn luyện. OA trên mẫu C2 (cùng nhãn tham chiếu): 0,669 ± 0,037, so với 0,664 ± 0,036 trước đó. Mức thay đổi nằm trong khoảng sai số, và mẫu C2 không có nhãn tham chiếu lớp 3.

Kiểm tra bằng mắt 24 đối tượng lớp 3 ngẫu nhiên (ảnh Esri cũ và S2 2026): khoảng một nửa trông là vườn (cà phê thung lũng Mường Ảng, vườn trên đồi), nửa còn lại giống rừng hoặc cây bụi tái sinh. Độ chính xác lớp 3 chưa đo được.

Giới hạn: mẫu lớp 3 chỉ từ Tuần Giáo và Mường Ảng. Chưa tìm được vườn cao su xác nhận được trên ảnh. Ảnh Esri không rõ năm chụp và nhiều nơi phân giải thấp.

## Chia lớp rừng theo forestry

`tach_loai_rung.py` / `tach_loai_rung.log`: RF, kiểm định khối, mẫu cân bằng 3.000 đối tượng mỗi nhóm, nhãn là mã lô 2024 đã lọc theo ảnh mùa khô.

| Cách chia | macro-F1 (mẫu cân bằng) |
| --- | --- |
| 7 nhóm (giàu+TB, nghèo, kiệt, phục hồi, núi đá, tre nứa-hỗn giao, rừng trồng) | 0,47 |
| Theo trữ lượng (giàu+TB / nghèo / kiệt+phục hồi) | 0,56 |
| 4 nhóm (TN núi đất / TN núi đá / tre nứa và hỗn giao / rừng trồng) | 0,68 |
| 3 nhóm (TN / tre nứa và hỗn giao / rừng trồng) | 0,72 |

Bản đồ 10 lớp thử (`metrics_10lop.json`, lớp web `lulc_2026_10lop_thu`): 4 nhóm rừng. Huấn luyện cân bằng làm các nhóm hiếm bị vẽ thừa (rừng trồng 50 nghìn ha so với 6,8 nghìn ha trong dữ liệu lô), nên xác suất được nhân với tỷ lệ gốc mũ k, k = 0,75 chọn theo tỷ lệ diện tích nhãn lô. Diện tích: TN núi đất 343.576, núi đá 16.725, tre nứa và hỗn giao 18.406, rừng trồng 3.486 ha.

Mức khớp với mã lô 2024 ở các khối kiểm tra (không dùng huấn luyện, n = 50.040 đối tượng rừng): TN núi đất 0,92; núi đá 0,18; tre nứa và hỗn giao 0,20; rừng trồng 0,18. Nghĩa là ở tỷ lệ thật, ba nhóm hiếm chưa tách được tin cậy trên ảnh 10 m. Lớp 10 lớp chỉ để tham khảo; bản đồ chính vẫn 7 lớp.

## Cập nhật 19/12/2026 tối: lô cao su từ dữ liệu rừng, bản đồ 7 lớp v4 (bản chính)

Người dùng chọn giữ một lớp rừng. Bản đồ chính là 7 lớp.

**Nguồn mới (Việt Nam):** trong lớp lô `F4_DBR_2024:dienbien` (tnr.vnforest.gov.vn), trường `sldlr` ghi loài cây trồng. 1.314 lô có `sldlr` = `C.su` (cao su, 2.479 ha, trồng chủ yếu 2008–2013, mã RTG/DTR) hoặc `M.ca` (mắc ca, 59 ha, trồng 2023–2024, còn non nên không dùng). 651 lô cao su ≥ 0,5 ha (2.358 ha) được dùng làm nhãn gợi ý lớp 3 thay cho nhãn rừng. Danh sách mã lô ở `caosu_ids_b36.txt` (mã `id` tăng dần, lưu hiệu số theo hệ cơ số 36, ngăn bằng dấu chấm); hình học lấy từ bản tải lô rừng, không đăng lại. Trên ảnh 2026 các lô này có NDVI mùa mưa 0,87, mùa khô 0,75; bản đồ v2 xếp 78% vào rừng.

**Mẫu sửa:** 15 đối tượng bản đồ v3 gọi là cây công nghiệp nhưng ảnh cho thấy là rừng (11), ruộng (3), cỏ (1): `data/samples/mau_B_sua_lop3_2026-12-19.geojson`.

**Thử hiệu chỉnh tỷ lệ lớp bằng EM (Saerens et al. 2002), đã bỏ:** với xác suất RF, EM làm mất gần hết lớp hiếm (đô thị 4.510 → 1.355 ha, đất khác 1.348 → 7 ha ở k = 0,5), xem `metrics_thu_em_prior.json`.

**Kết quả v4** (`metrics_7lop_v4.json`): lớp 3 = 10.682 ha. Các xã nhiều nhất: Mường Pồn 1.443, Na Sang 1.284, Chiềng Sinh 1.028, Mường Mùn 656, Mường Toong 649, Tuần Giáo 593, Mường Nhé 593, Mường Ảng 585, Thanh Nưa 572 ha; khớp các xã cao su, cà phê, mắc ca theo báo chí. Diện tích lớp khác: đô thị 4.510, nông nghiệp 325.256, rừng 381.466, cây bụi-cỏ 169.975, mặt nước 4.527, đất khác 1.348 ha.

Kiểm tra:
- Lô cao su ở khối kiểm tra (không dùng huấn luyện, n = 341 đối tượng): 78% được gọi là cây công nghiệp, 12% rừng, 8% nông nghiệp.
- 24 đối tượng lớp 3 chọn ngẫu nhiên theo diện tích, xem ảnh Esri: 11 là vườn, rừng trồng hàng (cao su, vườn bậc thang), 7 là rừng hoặc cây bụi, 5 không chắc (thung lũng Mường Ảng, có thể là cà phê), 1 mây. Độ chính xác người dùng ước 0,48–0,70; mẫu nhỏ, khoảng tin cậy rộng.
- OA trên mẫu C2: 0,660 ± 0,038 (bản cũ 0,664). Mẫu C2 không có nhãn tham chiếu lớp 3, nên đối tượng chuyển sang lớp 3 đều tính là sai.
- Tham chiếu số liệu tỉnh: cao su > 5.000 ha, cà phê ~10.900 ha (~2.500 ha mới trồng 2026), mắc ca ~13.900 ha (~1.500 ha mới, ~3.000 ha cho thu hoạch năm 2025), chè 634 ha. Vườn non chưa khép tán nằm trong lớp nông nghiệp theo định nghĩa lớp.
