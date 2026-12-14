"""机器视觉确定性几何与光学公式模块（无数据库依赖，可供独立单测）。

当前内置 F01 样板公式，并预留 F01~F16 的注册扩展接口。
所有公式均执行单位/正数校验、除零保护与物理上下限判断；
输入缺失时返回 missing_fields，绝不编造默认数值。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Mapping

Params = Mapping[str, float | None]


@dataclass(frozen=True)
class FormulaResult:
    """确定性公式计算结果契约。"""

    formula_id: str
    name: str
    status: str
    result: float | None = None
    unit: str | None = None
    recommended_pixels: int | None = None
    warnings: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    message: str = ""


@dataclass(frozen=True)
class FormulaSpec:
    """公式注册描述，供 F01~F16 扩展。"""

    formula_id: str
    name: str
    description: str
    required_params: tuple[str, ...]
    handler: Callable[..., FormulaResult]


RESERVED_FORMULA_IDS: tuple[str, ...] = tuple(f"F{i:02d}" for i in range(2, 17))


def _positive_number(params: Params, name: str) -> tuple[float | None, str | None]:
    value = params.get(name)
    if value is None:
        return None, None
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return None, f"参数 {name} 必须为有限数值"
    return float(value), None


def calc_f01_required_pixels(fov_mm: float, min_defect_mm: float, oversampling_factor: float) -> FormulaResult:
    """F01：所需单边像素 = FOV / (最小缺陷 / 过采样系数)。"""
    values = (fov_mm, min_defect_mm, oversampling_factor)
    if not all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in values):
        return FormulaResult("F01", "所需单边像素", "error", message="输入参数必须为有限数值")
    if fov_mm <= 0 or min_defect_mm <= 0 or oversampling_factor <= 0:
        return FormulaResult("F01", "所需单边像素", "error", message="FOV、最小缺陷与过采样系数必须大于 0")
    if oversampling_factor < 1:
        return FormulaResult("F01", "所需单边像素", "error", message="过采样系数必须 >= 1（否则无法保证缺陷覆盖像素）")
    if min_defect_mm > fov_mm:
        return FormulaResult("F01", "所需单边像素", "error", message="最小缺陷尺寸不得大于视场 FOV，请检查检测需求")

    warnings: list[str] = []
    if oversampling_factor > 8:
        warnings.append("过采样系数超过常见工程范围（1~8），请确认是否必要")

    raw_pixels = fov_mm / (min_defect_mm / oversampling_factor)
    recommended = int(math.ceil(raw_pixels))
    if recommended > 65535:
        warnings.append("所需单边像素超过常见单芯片物理上限 65535，请增大 FOV、降低过采样或采用多相机拼接")
    if recommended < 64:
        warnings.append("所需单边像素低于 64，视场与缺陷比例异常，请复核输入")

    status = "warning" if warnings else "ok"
    message = "计算完成" if not warnings else "计算完成，但存在业务警告"
    return FormulaResult(
        formula_id="F01",
        name="所需单边像素",
        status=status,
        result=round(raw_pixels, 3),
        unit="pixel",
        recommended_pixels=recommended,
        warnings=tuple(warnings),
        message=message,
    )


FORMULA_REGISTRY: dict[str, FormulaSpec] = {
    "F01": FormulaSpec(
        formula_id="F01",
        name="所需单边像素",
        description="所需单边像素 = FOV / (最小缺陷 / 过采样系数)",
        required_params=("fov_mm", "min_defect_mm", "oversampling_factor"),
        handler=calc_f01_required_pixels,
    ),
}


def register_formula(spec: FormulaSpec) -> None:
    """预留 F01~F16 扩展注册入口；重复注册同一编号会被拒绝。"""
    if spec.formula_id in FORMULA_REGISTRY:
        raise ValueError(f"公式编号 {spec.formula_id} 已注册")
    FORMULA_REGISTRY[spec.formula_id] = spec


def calculate_formula(formula_id: str, params: Params) -> FormulaResult:
    """按公式编号执行计算，统一处理缺失参数与未知编号。"""
    spec = FORMULA_REGISTRY.get(formula_id)
    if spec is None:
        return FormulaResult(
            formula_id=formula_id,
            name="未知公式",
            status="unknown_formula",
            message="公式编号未定义（当前仅内置 F01，F02~F16 预留扩展）",
        )

    missing: list[str] = []
    for name in spec.required_params:
        value = params.get(name)
        if value is None:
            missing.append(name)
    if missing:
        return FormulaResult(
            formula_id=spec.formula_id,
            name=spec.name,
            status="missing_fields",
            missing_fields=tuple(missing),
            message="缺失参数: " + ", ".join(missing),
        )

    typed: dict[str, float] = {}
    for name in spec.required_params:
        value, err = _positive_number(params, name)
        if err is not None:
            return FormulaResult(spec.formula_id, spec.name, "error", message=err)
        assert value is not None
        typed[name] = value
    return spec.handler(**typed)


def catalog() -> list[dict[str, object]]:
    """返回公式目录，方便前端或文档展示。"""
    return [
        {
            "formula_id": spec.formula_id,
            "name": spec.name,
            "description": spec.description,
            "required_params": list(spec.required_params),
        }
        for spec in FORMULA_REGISTRY.values()
    ]
