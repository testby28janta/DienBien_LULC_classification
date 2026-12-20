import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from mua_kho_theo_ngay import features  # noqa: E402

n = np.nan


def test_clearing_last_date_and_missing_days():
    # điểm 1: phát nương trước ngày cuối; điểm 2: ngày cuối bị mây; điểm 3: chỉ có một ngày
    ndvi = [[0.7, 0.7, n], [0.6, 0.5, n], [0.2, n, 0.4]]
    days = [{"NDVI": np.array(v), "BSI": np.zeros(3), "NBR": np.array(v)} for v in ndvi]
    f = features(days, np.array([0.8, 0.8, 0.8]))
    np.testing.assert_allclose(f["NDVI_last"], [0.2, 0.5, 0.4])
    np.testing.assert_allclose(f["dNDVI"][:2], [0.5, 0.2])
    assert np.isnan(f["dNDVI"][2])
    np.testing.assert_allclose(f["NDVI_min"], [0.2, 0.5, 0.4])
    np.testing.assert_allclose(f["NDVI_amp"], [0.6, 0.3, 0.4])
