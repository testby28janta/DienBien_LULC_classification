# Mẫu B do Claude chọn và duyệt (19/12/2026)

Tệp: `data/samples/mau_B_claude_2026-12-19.geojson`, 521 đa giác (đối tượng 1 ha của lần phân đoạn `obj_ha=1`, `compactness=0.5`).

| Lớp | Số mẫu | Cách lấy |
| --- | --- | --- |
| 1 Built-up | 209 | 299 ứng viên `auto_label.py`; duyệt trên ảnh S2 hai mùa (`chips.py`): bỏ 67 (mép ảnh, mây, sông, bãi bồi), chuyển 23 sang lớp 7 (công trường, đất san lấp) |
| 2 Agriculture | 68 | Đối tượng có nhãn lô DNN, xanh mùa mưa và trống mùa khô (`agri_shrub.py`), 90 ứng viên, bỏ 22 (mây, khói, mép ảnh, bản) |
| 3 Industrial crops | 13 | Vườn cà phê quanh thị trấn Mường Ảng, giải đoán trên ảnh Esri World Imagery z16 đến z17 (`seeds.py`), độ tin cậy 1; chưa có cao su, mắc ca |
| 5 Shrub-grass | 31 | Đối tượng có nhãn lô DT1, DT2, xanh vừa ở cả hai mùa, không trống mùa khô; 90 ứng viên, bỏ 59 (phần lớn do khói mù ở ảnh mùa khô tháng 3 đến 4) |
| 6 Water | 105 | 114 ứng viên tự động, bỏ 9 (lòng hồ cạn mùa khô, ruộng ngập) |
| 7 Other land | 95 | 131 ứng viên, bỏ 59 (phần lớn là sông đục mùa mưa), cộng 23 từ lớp 1 |

Quyết định duyệt từng ứng viên ghi trong `apply_review.py` (số thứ tự theo tờ ảnh của `chips.py`). Giới hạn: người duyệt là mô hình AI nhìn ảnh 10 m, không có thực địa; lớp 3 rất ít mẫu. Mẫu C (đánh giá) vẫn phải do người gán mù.
