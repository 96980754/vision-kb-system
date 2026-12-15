# 机器视觉智能问答与选型系统（vision-kb-system）

面向机器视觉售前与方案设计的离线内网问答与选型系统：
**LibreChat（源码二次开发，对话与 Artifacts 预览）+ 本地自托管 Sandpack（离线 HTML/React 方案渲染）+ FastMCP/FastAPI（确定性公式、参数查询、知识图谱检索、方案导出）+ LightRAG（向量 + 图谱混合检索）+ 本地离线 Embedding 服务 + PostgreSQL（硬件参数与审计日志）+ Streamlit（管理员审计与知识反哺）**。

---

## 一、Docker 一键启动与自动化体检

```bash
cd vision-kb-system
cp .env.example .env
# 编辑 .env：填入 LLM_API_KEY（OpenAI 兼容商业模型 API Key）及安全密钥

# 1. 校验编排语法
docker compose config --quiet

# 2. 构建（librechat 源码镜像、embedding、mcp_server、admin_panel）并启动全栈
docker compose up -d --build

# 3. 检查容器状态（所有服务应为 Up / healthy）
docker compose ps

# 4. 运行全链路自动化体检脚本
python3 scripts/smoke_test.py
```

首次启动会自动完成：
- 从 `./librechat/` 本地源码构建 LibreChat 镜像并挂载 `./config/librechat.yaml`；
- 启动本地离线 `vision-embedding`（`BAAI/bge-m3`，1024 维、8192 窗口，ONNX CPU 推理，模型缓存持久化在 `./volumes/embedding`；也可通过 `.env` 无缝切换商业 8k 窗口 Embedding API）；
- 在 PostgreSQL 执行 `config/init.sql`，创建 `audit_logs` 与 `hardware_cameras` 示例表；
- 构建 `mcp_server` / `admin_panel` 镜像并生成 Word 方案书母版；
- 启动 MongoDB、本地 Sandpack Bundler、Sandpack Static Preview 与 LightRAG。

> **部署到甲方局域网服务器：只改一行**
> 将 `.env` 中 `HOST_IP=localhost` 改为局域网可达 IP（如 `HOST_IP=192.168.1.50`），再执行 `docker compose up -d`。
> `SANDPACK_BUNDLER_URL`、`SANDPACK_STATIC_BUNDLER_URL`、`DOMAIN_CLIENT/DOMAIN_SERVER` 与 `EXPORT_BASE_URL` 均由 Compose 依据 `HOST_IP` 自动拼装。
> **严禁**把 Sandpack URL 写成 Docker 内部容器名（浏览器 iframe 直接访问宿主机地址）。

停止与重建：
```bash
docker compose down                 # 停止并移除容器（保留 volumes/ 数据卷）
docker compose up -d --build        # 重建自定义镜像并启动
```

---

## 二、本地修改 `librechat/client/src/` 前端热更新与重新打包

> 修改前端前请务必遵守 `AGENTS.md` 第 1 节「LibreChat 源码修改边界（外科手术原则）」：仅在 `librechat/client/src/` 内做最小侵入改动，不改 `librechat/package.json` 核心依赖，不改 `librechat/api/` 内核逻辑。

### 1. 本地 Vite 热更新开发调试（推荐日常改界面使用）

前提：已通过 `docker compose up -d` 启动后端容器（LibreChat 后端监听 `http://localhost:3080`）。

```bash
cd librechat
npm ci                              # 首次安装依赖
npm run build:packages              # 首次构建共享 workspace 包
npm run frontend:dev                # 启动 Vite 热更新开发服务器（默认代理 /api 至 localhost:3080）
```

### 2. 前端修改完成后重新打包并更新 Docker 镜像

```bash
# 在项目根目录 vision-kb-system/ 执行：
docker compose build librechat
docker compose up -d librechat

# 验证首页与 MCP 连接恢复正常
python3 scripts/smoke_test.py
```

---

## 三、服务端口清单与访问地址

| 服务 | 容器名 | 宿主机端口（.env 变量） | 镜像来源 | 说明 |
|---|---|---|---|---|
| LibreChat | `vision-librechat` | `3080` (`LIBRECHAT_PORT`) | 本地源码构建 `./librechat` | 对话入口 / Artifacts 预览 / MCP 客户端 |
| MongoDB | `vision-mongodb` | 内部 `27017` | `mongo:7` | LibreChat 用户与会话存储（仅 `vision_net` 内部访问） |
| Sandpack Bundler | `vision-sandpack-bundler` | `3090` (`SANDPACK_BUNDLER_PORT`) | `ghcr.io/librechat-ai/codesandbox-client/bundler:latest` | 离线 React/TS Artifacts 打包服务 |
| Sandpack Static | `vision-sandpack-static` | `3091` (`SANDPACK_STATIC_PORT`) | `nginx:alpine` + `config/sandpack-static.conf` | 离线 HTML/SVG/Markdown 静态预览（支持相对重定向与 CORS） |
| Local Embedding | `vision-embedding` | 内部 `8080` | 本地构建 `./embedding_service` | 本地离线 OpenAI 兼容 `/v1/embeddings`（默认 `BAAI/bge-m3`，1024 维、8192 窗口；支持 `.env` 切换商业 8k Embedding API） |
| LightRAG（可控引擎） | `vision-lightrag` | `9621` (`LIGHTRAG_PORT`) | 本地构建 `./rag_service` (`lightrag-hku`) | 内嵌 Python 知识图谱引擎：支持 `/kg/custom` 精准三元组注入、`/documents/text` 与品牌护栏检索 `/query` |
| PostgreSQL | `vision-postgres` | `5432` (`POSTGRES_PORT`) | `postgres:16-alpine` | 硬件参数库 `hardware_cameras`、可调权重表 `selection_weights` 与审计日志 `audit_logs` |
| MCP Server | `vision-mcp-server` | `8000` (`MCP_SERVER_PORT`) | 本地构建 `./mcp_server` | FastMCP (`/mcp`) + FastAPI (`/health`, `/exports/*`) |
| Admin Panel | `vision-admin-panel` | `8501` (`ADMIN_PANEL_PORT`) | 本地构建 `./admin_panel` | Streamlit 审计看板、AI 盲区诊断与一键反哺 LightRAG |

本地默认访问地址（`HOST_IP=localhost`）：
- LibreChat 对话与方案预览：http://localhost:3080
- Sandpack Bundler：http://localhost:3090
- Sandpack Static Preview：http://localhost:3091
- LightRAG 可控引擎健康检查与图谱统计：http://localhost:9621/health 、http://localhost:9621/kg/stats
- MCP 健康检查：http://localhost:8000/health
- 方案导出下载前缀：http://localhost:8000/exports/<filename>
- Streamlit 管理员后台：http://localhost:8501

---

## 四、MCP 工具与模块分工

`mcp_server/server.py` 通过 Streamable HTTP（`http://mcp_server:8000/mcp`）暴露 4 个统一审计工具：
1. `calc_vision_formula`：F01 确定性光学/几何计算（F02~F16 预留注册扩展）；
2. `query_hardware_sql`：PostgreSQL 参数化查询 + 14 品牌护栏 + 规则打分，未命中返回“参数库未收录”；
3. `search_knowledge_graph`：调用 LightRAG `/query`（`hybrid` 模式）进行知识图谱与向量混合检索；
4. `render_and_export_solution`：一次生成单文件离线 HTML + `.docx` 方案书 + `.xlsx` BOM 清单并返回宿主机下载 URL。

| 成员 | 负责模块 | 主要入口 |
|---|---|---|
| A：基础设施与前端底座 | Compose、离线 Sandpack、本地 Embedding、LibreChat UI 定制 | `docker-compose.yml`、`config/`、`embedding_service/`、`librechat/client/src/` |
| B：确定性计算与硬件选型 | F01~F16 公式、SQL 查询与打分、品牌/档位护栏 | `mcp_server/formulas.py`、`mcp_server/selector.py`、`tests/` |
| C：MCP 服务与方案导出 | MCP 工具注册与审计、HTML/Word/Excel 渲染 | `mcp_server/server.py`、`mcp_server/renderer.py`、`mcp_server/templates/` |
| D：管理员看板与数据运营 | Streamlit 审计与反哺、CSV 批量入库、体检与评测脚本 | `admin_panel/app.py`、`scripts/` |

公共规范见根目录 `AGENTS.md`（`CLAUDE.md` 与 `.cursor/rules/project-rules.mdc` 均指向该规范）。

---

## 五、私有 Git 仓库推送命令

```bash
# 确认 .env、volumes/、exports/、node_modules/ 等未被跟踪
git status

# 绑定私有远程并推送 main 与 dev 分支
git remote add origin git@github.com:<你的组织或用户名>/vision-kb-system.git
git push -u origin main
git push -u origin dev
```
