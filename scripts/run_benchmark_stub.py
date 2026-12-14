"""批量读取评测基准集 Excel 并进行公式回归测试的脚手架脚本。

用法：
    python scripts/run_benchmark_stub.py path/to/benchmark.xlsx [--output result.json]
Excel 第一行为表头，建议列：question, formula_id, fov_mm, min_defect_mm,
oversampling_factor, expected_result
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp_server"))
from formulas import calculate_formula  # noqa: E402


def parse_number(value: Any) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return float(value)


def evaluate_row(row: dict[str, Any]) -> dict[str, Any]:
    question = str(row.get("question") or "").strip()
    formula_id = str(row.get("formula_id") or "F01").strip()
    params = {
        "fov_mm": parse_number(row.get("fov_mm")),
        "min_defect_mm": parse_number(row.get("min_defect_mm")),
        "oversampling_factor": parse_number(row.get("oversampling_factor")),
    }
    if all(value is None for value in params.values()):
        return {"question": question, "status": "SKIP", "message": "非公式评测行，脚手架暂未接入对话评测"}
    result = calculate_formula(formula_id, params)
    expected = parse_number(row.get("expected_result"))
    passed = (
        expected is not None
        and result.result is not None
        and abs(result.result - expected) <= 0.01
    )
    return {
        "question": question,
        "formula_id": formula_id,
        "actual": result.result,
        "expected": expected,
        "status": "PASS" if passed else ("FAIL" if expected is not None else result.status.upper()),
        "message": result.message,
    }


def run_benchmark(xlsx_path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(xlsx_path, data_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    results: list[dict[str, Any]] = []
    for values in rows[1:]:
        if all(value is None for value in values):
            continue
        record = dict(zip(headers, values))
        results.append(evaluate_row(record))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="评测基准集回归测试脚手架")
    parser.add_argument("xlsx_path", type=Path, help="评测基准 Excel 路径")
    parser.add_argument("--output", type=Path, default=None, help="可选：结果 JSON 输出路径")
    args = parser.parse_args()
    if not args.xlsx_path.is_file():
        print(f"基准集文件不存在: {args.xlsx_path}")
        return 1
    results = run_benchmark(args.xlsx_path)
    if args.output:
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for item in results:
        print(json.dumps(item, ensure_ascii=False))
    failed = sum(1 for item in results if item["status"] == "FAIL")
    print(f"共 {len(results)} 条，FAIL {failed} 条")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
