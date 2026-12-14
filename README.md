# 机器视觉智能问答与选型系统（vision-kb-system）

面向机器视觉售前/方案设计的离线内网问答与选型系统：
LibreChat（对话与 Artifacts 预览）+ 本地自托管 Sandpack（离线 HTML 方案渲染）+ FastMCP/FastAPI（确定性公式、参数查询、知识图谱检索、方案导出）+ LightRAG（向量 + 图谱混合检索）+ PostgreSQL（硬件参数与审计日志）+ Streamlit（管理员审计与知识反哺）。

## 一、快速启动

```bash
cd vision-kb-system
cp .env.example .env
# 编辑 .env：填入 LLM_API_KEY（OpenAI 兼容商业模型 API Key）及必填项
docker compose up -d --build
docker compose ps
```

> 大模型与向量说明：`LLM_*` 为对话/方案生成用商业大模型（OpenAI 兼容，如 DeepSeek-V3/Qwen-Max）；LightRAG 混合检索还需要一个支持 embeddings 的 OpenAI 兼容服务，请通过 `EMBEDDING_BASE_URL` / `EMBEDDING_API_KEY` / `EMBEDDING_MODEL` 配置（DeepSeek 对话接口不提供 embeddings；未配置可用嵌入服务时，`search_knowledge_graph` 会返回结构化可读错误并写入 `audit_logs`，不影响其他工具）。
>
> 离线/内网说明：若部署环境无法访问 `ghcr.io`，可用官方 PyPI 包 `lightrag-hku[api]` 构建本地镜像并打 tag 为 `ghcr.io/hkuds/lightrag:latest`，`docker-compose.yml` 无需修改。

首次启动会自动：
- 在 PostgreSQL 执行 `config/init.sql`，创建 `audit_logs` 与 `hardware_cameras` 示例表；
- 构建 `mcp_server` / `admin_panel` 镜像并生成 Word 方案书母版；
- 启动 LibreChat、MongoDB、本地 Sandpack bundler 与静态预览服务、LightRAG。

停止：`docker compose down`（保留 `volumes/` 数据卷目录）；重建：`docker compose up -d --build`。

## 二、部署到甲方服务器：只改一行

在 `.env` 中只修改 `HOST_IP`：

```dotenv
HOST_IP=192.168.1.50   # 改为甲方局域网内可达的服务器 IP
```

然后重新执行 `docker compose up -d`。`docker-compose.yml` 会自动用 `HOST_IP` 拼装：
- `SANDPACK_BUNDLER_URL=http://${HOST_IP}:3090`
- `SANDPACK_STATIC_BUNDLER_URL=http://${HOST_IP}:3091`
- LibreChat 访问域名 `DOMAIN_CLIENT/DOMAIN_SERVER=http://${HOST_IP}:3080`
- 方案导出下载地址 `EXPORT_BASE_URL=http://${HOST_IP}:8000/exports`

> 说明：Sandpack URL 由用户浏览器 iframe 直接请求，必须填写宿主机/局域网可达 IP，严禁填 Docker 内部容器名。

## 三、服务端口清单

| 服务 | 容器名 | 宿主机端口（.env 变量） | 说明 |
|---|---|---|---|
| LibreChat | vision-librechat | 3080 (`LIBRECHAT_PORT`) | 对话入口 / Artifacts 预览 |
| LibreChat MongoDB | vision-mongodb | 内部 27017 | 仅 `vision_net` 内部访问 |
| Sandpack Bundler | vision-sandpack-bundler | 3090 (`SANDPACK_BUNDLER_PORT`) | 离线 React/TS Artifacts 打包 |
| Sandpack Static Preview | vision-sandpack-static | 3091 (`SANDPACK_STATIC_PORT`) | 离线 HTML/SVG/Markdown 等静态预览（`static-browser-server` 中继资源） |
| LightRAG | vision-lightrag | 9621 (`LIGHTRAG_PORT`) | 知识图谱 WebUI + 混合检索 API |
| PostgreSQL | vision-postgres | 5432 (`POSTGRES_PORT`) | 硬件参数表与审计日志 |
| MCP Server | vision-mcp-server | 8000 (`MCP_SERVER_PORT`) | FastMCP（`/mcp`）+ FastAPI 健康检查/导出下载 |
| Admin Panel | vision-admin-panel | 8501 (`ADMIN_PANEL_PORT`) | Streamlit 审计与知识反哺看板 |

本地访问地址（默认 `HOST_IP=localhost`）：
- LibreChat：http://localhost:3080
- Sandpack Bundler：http://localhost:3090
- Sandpack Static Preview：http://localhost:3091
- LightRAG：http://localhost:9621
- MCP 健康检查：http://localhost:8000/health
- 导出文件下载前缀：http://localhost:8000/exports/<filename>
- Streamlit 管理后台：http://localhost:8501

## 四、离线渲染与 MCP 工具说明

- `config/librechat.yaml` 已注册：
  - 自定义 OpenAI 兼容模型端点 `VisionLLM`（`apiKey`/`baseURL` 从 `.env` 的 `LLM_API_KEY`/`LLM_BASE_URL` 读取，模型列表自动 fetch）；
  - MCP 服务 `vision-kb`：`http://mcp_server:8000/mcp`（Streamable HTTP）；
  - 默认固定 `artifacts` 与 `mcp` 工具到输入栏。
- `mcp_server/server.py` 暴露 4 个工具（均带 `audit_logs` 统一审计装饰器）：
  1. `calc_vision_formula`：F01 所需单边像素 = FOV / (最小缺陷 / 过采样系数)，F02~F16 预留扩展接口；
  2. `query_hardware_sql`：PostgreSQL 参数化查询 + 品牌护栏 + 规则加权打分，未命中返回“参数库未收录”；
  3. `search_knowledge_graph`：HTTP 调用 LightRAG `/query`（hybrid 模式）；
  4. `render_and_export_solution`：生成单文件自包含 HTML（仅内联 CSS/SVG，无外网 CDN）+ `.docx` 方案书 + `.xlsx` BOM 表，并返回下载 URL。
- `mcp_server/formulas.py` 为纯函数模块，无数据库依赖；`selector.py` 负责 SQL/兼容校验/打分；`templates/` 存放离线 HTML 模板与 Word 母版初始化脚本。

## 五、4 人分工模块入口

| 成员 | 负责模块 | 主要入口文件 |
|---|---|---|
| A：基础设施与部署 | Compose、端口、环境变量、离线 Sandpack、备份 | `docker-compose.yml`、`.env.example`、`config/librechat.yaml`、`config/init.sql`、`config/sandpack-preview/` |
| B：确定性计算与硬件选型 | F01~F16 公式、SQL 查询与打分、品牌/档位护栏 | `mcp_server/formulas.py`、`mcp_server/selector.py`、`tests/` |
| C：MCP 服务与方案导出 | MCP 工具注册与审计、HTML/Word/Excel 渲染 | `mcp_server/server.py`、`mcp_server/renderer.py`、`mcp_server/templates/` |
| D：管理员看板与数据运营 | Streamlit 审计分析、知识反哺、CSV 导入与评测基准 | `admin_panel/app.py`、`scripts/import_csv_template.py`、`scripts/run_benchmark_stub.py` |

公共规范见根目录 `AGENTS.md`（所有 AI 编程助手统一读取），`CLAUDE.md` 与 `.cursor/rules/project-rules.mdc` 为兼容入口。

## 六、私有 Git 远程绑定命令

```bash
# 在已配置 SSH Key 的机器上（主分支 main、开发分支 dev 已建好）
git remote add origin git@github.com:<你的组织或用户名>/vision-kb-system.git
git push -u origin main
git push -u origin dev
```

推送到私有仓库前确认 `git status` 中不包含 `.env`、`volumes/`、`exports/`、`raw_data/`（已由 `.gitignore` 忽略）。

## 七、常用运维命令

```bash
docker compose ps
docker compose logs -f --tail=100 librechat mcp_server
docker compose up -d --build
docker compose down
# 进入 MCP 容器自测导出/工具
docker compose exec mcp_server python -c "import server; print(server._health)"
```
