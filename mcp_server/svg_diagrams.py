"""机器视觉动态参数化 SVG 绘图模块（预留扩展骨架，支持 2.5D 等轴测素材拼装）。

后续扩展目标（4号成员负责）：
- multi_station_overview：多工位/多相机视觉系统整体布局图；
- shaft_rotary_linescan：轴棒圆柱旋转机构 + 线扫相机 + 线光源光路图；
- standard_workflow：上料触发 → 拍照 → 定位 → 检测/亚像素测量 → OK/NG 剔除标准工作流程图；
- 单工位光学图：brightfield_ring / darkfield_low_angle / coaxial / backlight / 3d_laser_triangulation。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ASSETS_2_5D_DIR = Path(__file__).resolve().parent / "assets" / "svg_2_5d"


def load_2_5d_manifest() -> dict[str, Any]:
    """加载 2.5D 矢量元件清单（无外部网络依赖）。"""
    manifest_path = ASSETS_2_5D_DIR / "manifest.json"
    if not manifest_path.is_file():
        return {"version": "1.0", "assets": []}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def list_available_diagrams() -> tuple[str, ...]:
    """返回支持的动态 SVG 图表类型清单。"""
    return (
        "multi_station_overview",
        "shaft_rotary_linescan",
        "standard_workflow",
        "brightfield_ring",
        "darkfield_low_angle",
        "coaxial",
        "backlight",
        "3d_laser_triangulation",
    )
