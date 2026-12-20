import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from ap_nhom import apply, parse_gan  # noqa: E402


def test_apply_maps_groups_and_keeps_rest() -> None:
    cls = np.array([2, 5, 4, 3, 0, 1], np.uint8)
    grp = np.array([1, 3, 55, 0, 3, 99], np.uint8)
    out = apply(cls, grp, parse_gan("1=5,3=5,55=8"))
    assert out.tolist() == [5, 5, 8, 3, 0, 1]   # nhóm 99 không nêu: giữ; ngoài vùng giữ 0


def test_parse_gan_rejects_bad_class() -> None:
    with pytest.raises(ValueError):
        parse_gan("3=9")
