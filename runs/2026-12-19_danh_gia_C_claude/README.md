# Đánh giá độ chính xác, mẫu C do Claude gán (19/12/2026) — chỉ để tham khảo

Bản đồ: OBIA với mẫu B `data/samples/mau_B_claude_2026-12-19.geojson` và nhãn lô rừng (lớp 2, 4, 5, 6). Mẫu C: 530 điểm ngẫu nhiên phân tầng theo lớp bản đồ (`data/samples/khoa_mau_C_KHONG_MO_khi_gan.csv`), gán mù trên ảnh S2 năm 2026 (mùa mưa 9–11, mùa khô 1–4, giả màu NIR-SWIR-Red), ô 3 × 3 điểm ảnh, không xem lớp bản đồ; tờ ảnh dựng bằng `chipsC.py`. Kết quả: `olofsson.txt`, `ma_tran_nham_lan.txt`, nhãn từng điểm: `data/samples/mau_C_claude_gan_2026-12-19.csv`.

Giới hạn, phải nêu khi dùng số liệu này:

- Người gán là Claude, chính là người đã chọn mẫu B: tham chiếu không độc lập với bản đồ theo nghĩa chặt.
- Chỉ có ảnh 10 m, không có thực địa hay ảnh độ phân giải cao năm 2026: không nhận ra cây công nghiệp (gán được 1 điểm lớp 3), ranh giới rừng với cây bụi và bản nhỏ dưới tán dễ sai.
- 324 trên 530 điểm có độ tin cậy 1 (thấp). Ở các điểm tin cậy 2 đến 3, bản đồ khớp 79,6 %; ở điểm tin cậy 1 chỉ 43,5 %.
- Diện tích rừng hiệu chỉnh (568 nghìn ha) cao hơn số liệu kiểm kê rừng của tỉnh (độ che phủ khoảng 45,5 %, tức khoảng 435 nghìn ha): dấu hiệu người gán đã tính một phần cây bụi, rừng non là rừng.
