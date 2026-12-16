# 贡献指南（CONTRIBUTING）

面向机器视觉售前与方案设计的离线内网问答与选型系统，由多个模块并行开发。

提交任何代码前请先读 [AGENTS.md](AGENTS.md)：架构边界、业务红线、安全规范都在那里，属于强制条款。本文件只约定协作流程。

## 1. 环境准备

| 用途 | 要求 |
|---|---|
| 全栈运行 | Docker Engine + Compose v2 |
| 脚本与测试 | Python 3.11+ |
| 前端热更新 | Node.js 20+ / npm |

首次启动：

```bash
cp .env.example .env          # 填入 LLM_API_KEY、HOST_IP 等
docker compose config --quiet # 校验编排
docker compose up -d --build
python3 scripts/smoke_test.py # 全链路体检
```

日常开发建议保持后端容器常驻，前端用 Vite 热更新：

```bash
cd librechat
npm ci
npm run build:packages
npm run frontend:dev
```

## 2. 分支模型

| 分支 | 用途 |
|---|---|
| `main` | 可部署版本，只接受 `dev` 的发布合并与 `hotfix/*` |
| `dev` | 日常集成，功能与修复分支默认合入这里 |
| `feat/<模块>-<简述>` | 新功能 |
| `fix/<模块>-<简述>` | 缺陷修复 |
| `docs/<简述>` `chore/<简述>` | 文档与工程杂项 |

分支统一从最新 `dev` 切出：

```bash
git fetch origin
git switch -c feat/selector-brand-guard origin/dev
```

## 3. 提交信息

采用 Conventional Commits，`scope` 使用模块名，正文写清业务口径而非实现流水账。

```
feat(mcp): 新增 F03 景深计算工具并补齐单位校验
fix(selector): 修正品牌护栏大小写匹配导致的漏召回
docs(agents): 补充 SQL 参数化绑定条款
```

可用 scope：`infra` `librechat` `mcp` `rag` `embedding` `admin` `data` `docs` `tests`。

## 4. 改动边界

- 只改自己负责的模块；需要跨模块修改时先开 issue 说明影响范围，得到模块负责人确认再动手。
- 业务计算、选型规则、文档生成只允许留在 Python 服务层（`mcp_server/`、`rag_service/`），不得写进 LibreChat 的 Node.js 层。
- 修改 `docker-compose.yml`、`config/init.sql`、`.env.example` 或公共环境变量前，必须在 PR 描述中单列影响说明。
- 不把第三方组件源码拉进仓库；前端定制仅限 `librechat/client/src/` 内最小侵入改动。

## 5. 自测要求

PR 必须能复现以下检查，并在描述中贴结果：

```bash
python -m pytest tests/ -q
docker compose config --quiet
python3 scripts/smoke_test.py
```

- 改前端：`npm run frontend:dev` 手测后，再 `docker compose build librechat && docker compose up -d librechat` 复测首页与 MCP 连接。
- 改公式或选型：附最小样例（输入 → 期望输出），覆盖边界与除零、单位异常场景。
- 改方案模板或渲染：确认输出为单文件自包含 HTML，无任何外网 CDN 引用。
- 改知识图谱或嵌入：说明对已有图谱与检索阈值的影响。

## 6. 禁止提交的内容

`.env`、`volumes/`、`exports/`、`node_modules/`、模型缓存、数据库转储、真实厂商报价单，以及 `debug_*.py`、`test_temp.py`、`*.bak`、`old_*` 一类调试残留。

密钥、IP、端口一律走环境变量，禁止硬编码。

## 7. PR 流程

1. 非协作者先 fork 仓库；协作者直接在本仓库建分支。
2. 从最新 `dev` 切出分支并提交，推送到自己的远端。
3. 向 `dev` 发起 PR（仅 `hotfix/*` 直接对 `main`，合并后需回合并到 `dev`）。
4. PR 标题沿用提交信息规范；描述按下方模板填写。
5. 至少 1 名模块负责人或项目负责人 review 通过后，使用 Squash merge 合并。
6. 合并后删除源分支，并确认 `dev` 上全链路体检通过。

PR 描述模板：

```markdown
## 改动目的
（一句话说明解决什么问题）

## 涉及模块
（infra / librechat / mcp / rag / embedding / admin / data）

## 自测结果
- [ ] python -m pytest tests/ -q
- [ ] docker compose config --quiet
- [ ] python3 scripts/smoke_test.py
- [ ] 前端改动已重建镜像复测（如有）
（粘贴关键输出或截图）

## 配置与数据影响
（是否改动 .env、docker-compose.yml、config/init.sql，是否需要迁移或重新入库）
```

## 8. 文档同步

- 业务口径或红线变化：同步更新 `AGENTS.md` 对应小节。
- 新增或调整 MCP 工具：更新 `README.md` 第四节工具表。
- 新增 Skill：放入 `skills/<skill-name>/`，并同步到 LibreChat 技能面板。

## 9. 问题反馈

提交 issue 时请附：复现步骤、容器状态（`docker compose ps`）、相关服务日志片段、`.env` 中与问题相关的非敏感配置项。不要粘贴完整密钥。
