"""方案渲染与导出模块：离线自包含 HTML、Word 方案书与 Excel BOM。"""

from __future__ import annotations

import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docxtpl import DocxTemplate
from jinja2 import Environment, FileSystemLoader, select_autoescape
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from pydantic import BaseModel, ConfigDict, Field, field_validator

from selector import ALLOWED_BRANDS, ALLOWED_PRICE_TIERS
from templates.init_word_template import create_word_template

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


class FormulaSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    formula_id: str
    name: str = ""
    result: float | None = None
    unit: str = ""
    message: str = ""


class SelectedHardware(BaseModel):
    model_config = ConfigDict(extra="ignore")

    category: str = ""
    brand: str = ""
    model: str
    reason: str = ""
    price_tier: str = ""
    drawing_path: str | None = None

    @field_validator("brand")
    @classmethod
    def check_brand(cls, value: str) -> str:
        if value and value not in ALLOWED_BRANDS:
            raise ValueError("品牌必须使用参数库内 14 个标准品牌（中文名/英文名）")
        return value

    @field_validator("price_tier")
    @classmethod
    def check_tier(cls, value: str) -> str:
        if value and value not in ALLOWED_PRICE_TIERS:
            raise ValueError("价格仅允许档位：经济/主流/高端")
        return value


class BomItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    category: str = "未分类"
    brand: str = ""
    model: str
    quantity: int = Field(default=1, ge=1)
    key_params: str = ""
    price_tier: str = ""
    drawing_path: str | None = None
    note: str = ""

    @field_validator("brand")
    @classmethod
    def check_brand(cls, value: str) -> str:
        if value and value not in ALLOWED_BRANDS:
            raise ValueError("品牌必须使用参数库内 14 个标准品牌（中文名/英文名）")
        return value

    @field_validator("price_tier")
    @classmethod
    def check_tier(cls, value: str) -> str:
        if value and value not in ALLOWED_PRICE_TIERS:
            raise ValueError("价格仅允许档位：经济/主流/高端")
        return value


class OpticalLayout(BaseModel):
    model_config = ConfigDict(extra="ignore")

    fov_mm: float | None = None
    working_distance_mm: float | None = None
    min_defect_mm: float | None = None
    oversampling_factor: float | None = None
    notes: str = ""


class SolutionPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1)
    customer: str = ""
    summary: str = ""
    requirements: list[str] = Field(default_factory=list)
    formula_results: list[FormulaSummary] = Field(default_factory=list)
    selected_hardware: list[SelectedHardware] = Field(default_factory=list)
    bom: list[BomItem] = Field(default_factory=list)
    layout: OpticalLayout = Field(default_factory=OpticalLayout)
    notes: list[str] = Field(default_factory=list)


def _export_dir() -> Path:
    path = Path(os.getenv("EXPORT_DIR", "exports"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _public_url(filename: str) -> str:
    base = (os.getenv("EXPORT_BASE_URL") or "").rstrip("/")
    return f"{base}/{filename}" if base else f"/exports/{filename}"


def _slugify(title: str) -> str:
    """导出文件名仅保留 ASCII 安全字符，避免中文 URL 在部分客户端下载失败。"""
    cleaned = re.sub(r"[^0-9A-Za-z_-]+", "_", title).strip("_")
    return (cleaned[:40] or "solution")


def render_html(payload: SolutionPayload, generated_at: str) -> str:
    """渲染单文件自包含 HTML（仅内联 CSS/SVG，无任何外网 CDN 引用）。"""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html", "j2"]),
    )
    template = env.get_template("solution.html.j2")
    return template.render(**payload.model_dump(), generated_at=generated_at)


def _hardware_text(payload: SolutionPayload) -> str:
    if not payload.selected_hardware:
        return "暂无推荐硬件"
    lines = [
        f"{item.category or '硬件'}：{item.brand or '未提供'} {item.model}（价格档位：{item.price_tier or '未提供'}）"
        for item in payload.selected_hardware
    ]
    return "；".join(lines)


def _docx_context(payload: SolutionPayload, generated_at: str) -> dict[str, str]:
    formula_text = "；".join(
        f"{f.formula_id} {f.name}: {f.result if f.result is not None else '未提供'} {f.unit}"
        for f in payload.formula_results
    ) or "暂无公式计算结果"
    return {
        "title": payload.title,
        "customer": payload.customer or "未填写",
        "generated_at": generated_at,
        "summary": payload.summary or "未填写",
        "requirements_text": "；".join(payload.requirements) or "未填写",
        "formula_text": formula_text,
        "hardware_text": _hardware_text(payload),
        "notes_text": "；".join(payload.notes) or "无",
    }


def _append_bom_table(document: Document, payload: SolutionPayload) -> None:
    document.add_heading("五、硬件 BOM 表", level=1)
    headers = ["序号", "类别", "品牌", "型号", "数量", "关键参数", "价格档位", "尺寸图路径", "备注"]
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, text in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = text
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for index, item in enumerate(payload.bom, start=1):
        values = [
            str(index), item.category, item.brand or "未提供", item.model, str(item.quantity),
            item.key_params or "-", item.price_tier or "-", item.drawing_path or "未收录", item.note or "-",
        ]
        cells = table.add_row().cells
        for col, value in enumerate(values):
            cells[col].text = value


def render_docx(payload: SolutionPayload, generated_at: str, target: Path) -> Path:
    """使用 docxtpl 母版渲染 Word 方案书并追加 BOM 表。"""
    template_path = TEMPLATE_DIR / "solution_template.docx"
    if not template_path.exists():
        create_word_template(template_path)
    doc = DocxTemplate(str(template_path))
    doc.render(_docx_context(payload, generated_at))
    doc.save(str(target))
    document = Document(str(target))
    _append_bom_table(document, payload)
    document.save(str(target))
    return target


def render_xlsx(payload: SolutionPayload, target: Path) -> Path:
    """生成标准 .xlsx BOM 表与方案概览。"""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "BOM清单"
    headers = ["序号", "类别", "品牌", "型号", "数量", "关键参数", "价格档位", "尺寸图路径", "备注"]
    sheet.append(headers)
    header_fill = PatternFill("solid", fgColor="DCE8FF")
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
    for index, item in enumerate(payload.bom, start=1):
        sheet.append([
            index, item.category, item.brand or "未提供", item.model, item.quantity,
            item.key_params or "-", item.price_tier or "-", item.drawing_path or "未收录", item.note or "-",
        ])
    overview = workbook.create_sheet("方案概览")
    overview.append(["字段", "内容"])
    overview["A1"].font = Font(bold=True)
    overview["B1"].font = Font(bold=True)
    overview.append(["方案标题", payload.title])
    overview.append(["客户", payload.customer or "未填写"])
    overview.append(["方案摘要", payload.summary or "未填写"])
    overview.append(["检测需求", "；".join(payload.requirements) or "未填写"])
    overview.append(["备注", "；".join(payload.notes) or "无"])
    for column in ("A", "B"):
        overview.column_dimensions[column].width = 28 if column == "A" else 80
    workbook.save(str(target))
    return target


def render_solution(payload: SolutionPayload) -> dict[str, Any]:
    """一次生成 HTML / DOCX / XLSX 三个文件并返回下载信息。"""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    export_dir = _export_dir()
    stem = f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}-{_slugify(payload.title)}"
    html_path = export_dir / f"{stem}.html"
    docx_path = export_dir / f"{stem}.docx"
    xlsx_path = export_dir / f"{stem}.xlsx"

    html = render_html(payload, generated_at)
    html_path.write_text(html, encoding="utf-8")
    render_docx(payload, generated_at, docx_path)
    render_xlsx(payload, xlsx_path)
    return {
        "status": "ok",
        "message": "方案已生成并导出",
        "generated_at": generated_at,
        "html": html,
        "html_url": _public_url(html_path.name),
        "docx_url": _public_url(docx_path.name),
        "xlsx_url": _public_url(xlsx_path.name),
        "files": {
            "html": str(html_path),
            "docx": str(docx_path),
            "xlsx": str(xlsx_path),
        },
    }
