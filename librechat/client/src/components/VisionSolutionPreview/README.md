# VisionSolutionPreview（预留槽位 - 1号成员负责）

用于实现「右侧 `html_url` 极速实时方案预览面板」：
- 监听 MCP `render_and_export_solution` 返回的精简 `{html_url, docx_url, xlsx_url, pptx_url}`；
- 右侧直接通过离线 `iframe` 或 Sandpack 秒开渲染方案书，无需大模型逐字吐 HTML；
- 顶部提供一键下载 Word / Excel / PPT 与切换方案版式按钮。
