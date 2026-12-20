# Bản đồ chốt v9 (20/12/2026)

v9 giống v8, chỉ khác một điểm: nhóm C (mô hình phân vân giữa Rừng và Cây bụi-cỏ, 24.578 ha) được xếp vào **Rừng** thay vì Hỗn giao. Lý do: trong 12 điểm ngẫu nhiên gán mù ở nhóm này, 9 điểm là rừng (`runs/2026-12-20_cn_hon_giao/`). Người dùng duyệt thay đổi này.

Lệnh: `local/ap_nhom.py --gan 3=5,1=5,35=5,55=4,44=8,2=8,45=8,22=8,33=8,37=8,99=8`, áp lên bản đồ v7 có xác suất. Đánh giá bằng `runs/2026-12-20_v8_hon_giao/danh_gia_v8.py`.

## Diện tích (`area_by_class.csv`, ha) và đối chiếu thống kê

| Lớp | v9 | Số liệu đối chiếu |
| --- | --- | --- |
| Đô thị | 3.116 | Đất phi nông nghiệp 27.982 (kiểm kê 2024, gồm cả đường, nhà ở nông thôn, sông suối) |
| Nông nghiệp (cả vườn non) | 136.542 | Diện tích gieo trồng cây hằng năm 2024: 106.360; cộng vườn cà phê, mắc ca non và cây ăn quả, ước 110.000–130.000 |
| Cây công nghiệp (khép tán) | 4.935 | Cà phê 10.859, mắc ca 13.861, chè 634 (giữa 2026), cao su > 5.000; phần đã khép tán ước 10.000–20.000 |
| Rừng | 407.361 | 434.648 (hiện trạng rừng 2025), khoảng 426.000 (Chi cục Kiểm lâm, 3/2026) |
| Cây bụi-cỏ | 372.905 | Không có thống kê trực tiếp |
| Mặt nước | 4.130 | |
| Đất khác | 533 | |
| Hỗn giao | 25.606 | Theo mẫu: khoảng 1/5 cây CN, còn lại là rừng, cây bụi, vườn nhà |

Rừng + Hỗn giao = 432.967 ha.

## Độ chính xác trên mẫu C2 (`stehman_v9.txt`, ước lượng Stehman)

- **OA phần 7 lớp:** 0,706 ± 0,038, n = 735.
- **OA cả bản đồ:** 0,682 ± 0,038. Hỗn giao bị tính là sai vì C2 không có lớp này.

| Lớp | UA | PA |
| --- | --- | --- |
| Rừng | 0,96 | 0,69 |
| Cây bụi-cỏ | 0,43 | 0,84 |
| Nông nghiệp | 0,80 | 0,55 |

## Theo độ dốc (`dien_tich_theo_do_doc.csv`)

| Lớp | Dốc > 25° (ha) |
| --- | --- |
| Nông nghiệp | 29.487 |
| Cây CN | 3 |

## Giới hạn

- Mẫu C2, mẫu B và nhãn gán mù đều do Claude gán. Chưa có người giải đoán độc lập hay thực địa.
- Cây công nghiệp vẫn thiếu so với thống kê. Ở 10 m chưa tách được vườn khép tán khỏi rừng tái sinh.
- Rừng thấp hơn thống kê khoảng 6%. Mẫu C2 cho thấy cây bụi-cỏ còn chứa rừng (UA cây bụi 0,43).
