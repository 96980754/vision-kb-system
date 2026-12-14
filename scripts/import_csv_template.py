"""批量导入硬件参数 CSV 至 PostgreSQL 的脚手架脚本。

用法：
    python scripts/import_csv_template.py path/to/hardware.csv
CSV 表头需包含：brand, model, category, sensor_format, pixel_size_um,
resolution_w, resolution_h, max_fps, interface, lens_mount, price_tier,
dimensions_mm, drawing_path, notes
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp_server"))
from selector import ALLOWED_BRANDS, ALLOWED_PRICE_TIERS  # noqa: E402

REQUIRED_COLUMNS = ("brand", "model", "category", "price_tier")
INSERT_COLUMNS = (
    "brand", "model", "category", "sensor_format", "pixel_size_um",
    "resolution_w", "resolution_h", "max_fps", "interface", "lens_mount",
    "price_tier", "dimensions_mm", "drawing_path", "notes",
)


def validate_row(row: dict[str, str]) -> str | None:
    if any(not (row.get(col) or "").strip() for col in REQUIRED_COLUMNS):
        return "缺少必填列（brand/model/category/price_tier）"
    if row["brand"] not in ALLOWED_BRANDS:
        return "品牌不在 14 个标准品牌库中"
    if row["price_tier"] not in ALLOWED_PRICE_TIERS:
        return "价格档位仅支持 经济/主流/高端"
    return None


def to_int(value: str) -> int | None:
    return int(value) if value.strip() else None


def to_float(value: str) -> float | None:
    return float(value) if value.strip() else None


def build_params(row: dict[str, str]) -> dict[str, Any]:
    params = {col: (row.get(col) or "").strip() or None for col in INSERT_COLUMNS}
    params["resolution_w"] = to_int(params["resolution_w"] or "")
    params["resolution_h"] = to_int(params["resolution_h"] or "")
    params["pixel_size_um"] = to_float(params["pixel_size_um"] or "")
    params["max_fps"] = to_float(params["max_fps"] or "")
    return params


def import_csv(csv_path: Path) -> tuple[int, int]:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("缺少 DATABASE_URL 环境变量")
    engine = create_engine(database_url, pool_pre_ping=True)
    columns = ", ".join(INSERT_COLUMNS)
    values = ", ".join(f":{col}" for col in INSERT_COLUMNS)
    updates = ", ".join(f"{col} = EXCLUDED.{col}" for col in INSERT_COLUMNS if col not in ("brand", "model"))
    sql = text(
        f"INSERT INTO hardware_cameras ({columns}) VALUES ({values}) "
        f"ON CONFLICT (model) DO UPDATE SET {updates}"
    )
    imported, skipped = 0, 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for line_no, row in enumerate(reader, start=2):
            error = validate_row(row)
            if error:
                print(f"[skip] line {line_no}: {error}")
                skipped += 1
                continue
            with engine.begin() as conn:
                conn.execute(sql, build_params(row))
            imported += 1
    return imported, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description="导入硬件参数 CSV 到 PostgreSQL")
    parser.add_argument("csv_path", type=Path, help="CSV 文件路径")
    args = parser.parse_args()
    if not args.csv_path.is_file():
        print(f"CSV 文件不存在: {args.csv_path}")
        return 1
    imported, skipped = import_csv(args.csv_path)
    print(f"导入完成: 成功 {imported} 条, 跳过 {skipped} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
