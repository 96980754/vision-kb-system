"""formulas.py 最小单元测试（pytest）。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp_server"))
from formulas import calculate_formula  # noqa: E402


def test_f01_required_pixels_ok() -> None:
    result = calculate_formula(
        "F01",
        {"fov_mm": 100.0, "min_defect_mm": 0.5, "oversampling_factor": 3.0},
    )
    assert result.status == "ok"
    assert result.result == 600.0
    assert result.recommended_pixels == 600


def test_f01_missing_fields_never_defaults() -> None:
    result = calculate_formula("F01", {"fov_mm": 100.0, "min_defect_mm": 0.5})
    assert result.status == "missing_fields"
    assert result.missing_fields == ("oversampling_factor",)
    assert result.result is None


def test_f01_rejects_defect_larger_than_fov() -> None:
    result = calculate_formula(
        "F01",
        {"fov_mm": 10.0, "min_defect_mm": 20.0, "oversampling_factor": 2.0},
    )
    assert result.status == "error"
    assert result.result is None
