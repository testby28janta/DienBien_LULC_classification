"""Thành phần thật của lớp Hỗn giao (bản đồ v8) theo nhãn gán mù: ước lượng phân tầng theo nhóm (diện tích ± CI 95%).
Tầng: E, F, G (vòng 1, 16 điểm ngẫu nhiên mỗi nhóm) và C (vòng 2, 12 điểm ngẫu nhiên). Nhóm H (2.962 ha) không lấy mẫu."""
import numpy as np, pandas as pd

A = {"E": 12626, "F": 5054, "G": 4964, "C": 24578}   # ha, runs/2026-12-20_v8_hon_giao/README.md
TEN = {"1": "Đô thị", "2": "Nông nghiệp", "3": "Cây CN", "4": "Rừng", "5": "Cây bụi-cỏ", "6": "Mặt nước", "V": "Vườn nhà", "U": "Không rõ"}
d1 = pd.read_csv("nhan_mu_mo_khoa.csv", dtype={"nhan": str})
d2 = pd.read_csv("nhan_mu_vong2_mo_khoa.csv", dtype={"nhan": str})
d = pd.concat([d1[["nhom", "nhan"]], d2[d2.nhom == "C"][["nhom", "nhan"]]], ignore_index=True)
rows = []
for k, ten in TEN.items():
    est, var = 0.0, 0.0
    for h, Ah in A.items():
        y = (d[d.nhom == h].nhan == k).to_numpy(float)
        est += Ah * y.mean(); var += Ah ** 2 * y.var(ddof=1) / len(y)
    rows.append({"lop_that": ten, "dien_tich_ha": round(est), "ci95_ha": round(1.96 * np.sqrt(var))})
t = pd.DataFrame(rows)
t.to_csv("thanh_phan_hon_giao.csv", index=False, encoding="utf-8-sig")
print(t.to_string(index=False), "\ntổng:", t.dien_tich_ha.sum(), "ha của", sum(A.values()), "ha đã lấy mẫu")
print(pd.crosstab(d.nhom, d.nhan.map(TEN)))
