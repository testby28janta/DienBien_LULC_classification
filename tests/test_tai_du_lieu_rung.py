# Kiểm thử chia trang theo id, chạy lại và gộp, với máy chủ WFS giả (không gọi mạng)
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
import tai_du_lieu_rung as t  # noqa: E402

IDS = [i for i in range(1, 1204) if i % 97]          # 1..1203 có lỗ hổng id


def fake_get(params, **_):
    feats = lambda ids: [{"type": "Feature", "geometry": None, "properties": {"id": i, "maldlr": i % 99}} for i in ids]  # noqa: E731
    if "cql_filter" not in params:
        return {"totalFeatures": len(IDS), "features": feats(IDS[:1])}
    lo, hi = (int(x) for x in params["cql_filter"].replace("id >= ", "").split(" AND id < "))
    sel = [i for i in IDS if lo <= i < hi][:t.PAGE]
    return {"totalFeatures": len(sel), "features": feats(sel)}


def test_paging_resume_and_merge(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(t, "get", lambda p, **k: (calls.append(p), fake_get(p))[1])
    out = t.tai_lo_rung(tmp_path, delay=0)
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert sorted(r["properties"]["id"] for r in rows) == IDS
    n_first = len(calls)
    t.tai_lo_rung(tmp_path, delay=0)                  # chạy lại: chỉ hỏi tổng số, không tải lại khối nào
    assert len(calls) == n_first + 1


def test_lop_goi_y():
    assert [t.lop_goi_y(m) for m in (1, 64, 65, 76, 77, 83, 86, 87, 92, 93, 97, 98, None)] == [4, 4, 4, 4, 0, 5, 5, 5, 5, 2, 6, 0, 0]
    assert t.lop_goi_y(65, "C.su") == 3 and t.lop_goi_y(65, "Keo") == 4
