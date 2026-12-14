"""生成 docxtpl 使用的默认 Word 方案书母版（无外部模板文件依赖）。

可在镜像构建时或本地运行时执行：
    python templates/init_word_template.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document


def create_word_template(output_path: Path | None = None) -> Path:
    """创建包含 Jinja 占位符的标准 Word 模板并返回路径。"""
    base_dir = Path(__file__).resolve().parent
    target = output_path or (base_dir / "solution_template.docx")

    document = Document()
    document.add_heading("{{ title }}", level=0)
    document.add_paragraph("客户：{{ customer }}    生成时间：{{ generated_at }}")
    document.add_paragraph("方案摘要：{{ summary }}")

    document.add_heading("一、检测需求", level=1)
    document.add_paragraph("{{ requirements_text }}")

    document.add_heading("二、光学/几何计算", level=1)
    document.add_paragraph("{{ formula_text }}")

    document.add_heading("三、推荐硬件", level=1)
    document.add_paragraph("{{ hardware_text }}")

    document.add_heading("四、备注", level=1)
    document.add_paragraph("{{ notes_text }}")

    document.add_paragraph("说明：本方案参数以参数库为准，价格仅提供档位（经济/主流/高端），不含具体金额。")
    document.save(str(target))
    return target


if __name__ == "__main__":
    path = create_word_template()
    print(f"Word template generated: {path}")
