# 机器视觉技能库（Skills-as-Code）

本目录用于以 Git 版本化管理机器视觉系统的 **Skill（技能策略文档）**，供团队迭代评审，并可同步至 LibreChat 左侧「技能（Skills）」面板供甲方管理员直接在线调优，无需修改 Python 代码或重建镜像。

## 目录结构

- `vision-solution-generator/SKILL.md`：2D/3D/多工位视觉方案生成标准作业程序（SOP）
- `vision-fault-diagnosis/SKILL.md`：相机/镜头/光源/通信常见故障排查技能

## 职责边界

- **Skill（本目录）**：控制大模型的思考流程、缺参追问策略、多工位拆分逻辑、方案语气与章节侧重；
- **Python MCP（`mcp_server/`）**：负责确定性光学计算、PostgreSQL 真实型号查询、73 条兼容互斥硬校验与毫秒级离线渲染导出（HTML/Word/Excel/PPT）。
