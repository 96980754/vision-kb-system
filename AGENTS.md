# AGENTS.md — 机器视觉智能问答与选型系统 AI 编码规范

本规范对仓库内所有 AI 编程助手强制生效。生成、修改或重构任何代码前必须严格自检以下条款。

## 1. 架构与目录边界（拆盒 vs 黑盒黄金定局）

- **完全黑盒组件（绝不拉源码）**：PostgreSQL、MongoDB、Sandpack Bundler 与 Sandpack Static 100% 通过 `docker-compose.yml` 官方镜像运行，严禁将其源码拉入本仓库。
- **LibreChat 源码修改边界（外科手术原则）**：
  - 前端定制仅允许在 `librechat/client/src/` 下以最小侵入方式新增或局部修改 React 组件（如登录页品牌化、视觉参数快捷录入弹窗、导航栏管理员入口链接）。
  - 严禁随意升级或删改 `librechat/package.json` 中的核心依赖版本；严禁修改 `librechat/api/` 底层 SSE 消息流、认证加密与 MCP 协议通信核心逻辑。
  - 所有机器视觉业务计算、选型规则与文档生成逻辑必须 100% 留在 Python 服务层（`mcp_server/`、`rag_service/`）中，禁止将业务逻辑写进 LibreChat 的 Node.js 层。
- **全自控 Python 核心服务边界（自由度 100%，修改代码时只动目标模块）**：
  - `mcp_server/server.py`：仅负责 MCP 工具注册、路由与 `audit_logs` 统一审计装饰器，不堆砌具体计算/SQL 细节。
  - `mcp_server/formulas.py`：仅存放 F01~F16 确定性几何与光学计算纯函数（无数据库依赖，易于独立单测）。
  - `mcp_server/selector.py`：仅负责硬件参数 SQL 查询、配件兼容校验与加权打分排序；选型权重统一存储在 PostgreSQL `selection_weights` 表，禁止将业务调权写死在 `.py` 中。
  - `mcp_server/templates/`：仅存放方案 HTML 模板与 docxtpl Word 母版（Word 排版调整优先改母版而非硬编码）。
  - `mcp_server/assets/svg_2_5d/`：预留的 2.5D 等轴测工业视觉矢量元件素材库（相机/镜头/光源/机构/工件 + `manifest.json`），仅存放轻量 SVG，大体积厂商尺寸图 PNG 走外部卷挂载。
  - `mcp_server/svg_diagrams.py`：动态参数化 SVG 绘图模块（整体多机位布局图、轴棒旋转线扫图、标准工作流程图及单工位光路图）。
  - `skills/`：方案生成与故障排查等 Skill-as-Code 策略文档（同步至 LibreChat 技能面板供甲方调优，不耦合底层计算代码）。
  - `rag_service/`：通过 `pip install lightrag-hku` 内嵌可控的 Python 知识图谱引擎 + FastAPI，负责 `ainsert_custom_kg()` 精准三元组注入（`/kg/custom`）、文本入库（`/documents/text`）与带 14 品牌护栏/重排阈值钩子的混合检索（`/query`）。
  - `embedding_service/`：独立的本地离线 OpenAI 兼容文本嵌入微服务，仅为 `rag_service` 提供 `/v1/embeddings` 能力。
  - `admin_panel/`：独立的 Streamlit 管理员审计与知识反哺后台，通过数据库和 HTTP API 交互，严禁与 `mcp_server` / `rag_service` 产生循环导入。
  - `scripts/`：离线数据清洗导入、全链路自动化体检与评测基准回归脚本。
- 修改 `docker-compose.yml`、`config/init.sql` 或公共环境变量前，必须先向开发者说明影响范围。

## 2. 机器视觉业务铁律（一票否决红线）

- **严禁编造默认数值**：查询数据库字段为空、或命中未补录品类（如工控机、采集卡、线缆等）时，代码必须显式返回 `"参数库未收录"`，绝对禁止用 0、行业经验值或模糊兜底值冒充真实厂商参数。
- **确定性计算保护**：所有光学与几何公式必须包含单位校验、除零保护与物理上下限判断；超限时返回明确的业务警告文本，禁止吞掉异常或静默截断。
- **品牌与价格护栏**：所有选型与推荐逻辑严格限定在参数库内的 14 个品牌（统一使用 `中文名/英文名` 标准格式）；只允许输出“价格档位（经济/主流/高端）”，严禁在代码、提示词或模板中硬编码任何具体金额单价。
- **全离线内网渲染要求**：生成的 HTML 方案模板必须是单文件自包含结构（仅使用内联 CSS 与内联 SVG），严禁引用任何外网 CDN（如 Tailwind CDN、jsDelivr、unpkg、Google Fonts 等），确保在无外网环境下由本地 Sandpack 秒开渲染。

## 3. 代码整洁与工程规范（Python 3.11+）

- **强类型与契约校验**：所有公共函数与 MCP Tool 必须标注完整的 Python Type Hints；跨模块复杂入参/出参统一使用 Pydantic 模型或 dataclass 校验，禁止到处传递无结构的裸 dict。
- **短小单一职责**：单个函数不超过 60 行，单个文件不超过 400 行；超过时按职责拆分子函数，禁止嵌套超过 3 层的 if/try 面条代码。
- **干净的仓库卫生**：
  - 严禁在仓库中遗留 `test_temp.py`、`debug_*.py`、`*.bak`、`old_*` 等临时垃圾文件；单元测试统一放入 `tests/` 目录并使用 pytest 规范命名。
  - 注释只解释“为什么这么做（业务口径/边界原因）”，不写废话注释，不保留被注释掉的大段废弃代码。
- 未经确认，禁止随意向 `requirements.txt` 引入体积庞大的重型新依赖。

## 4. 安全与配置规范

- **零硬编码敏感信息**：所有 API Key、数据库密码、服务 IP 与端口（尤其是 `HOST_IP`、`SANDPACK_BUNDLER_URL`、`LLM_API_KEY`）必须统一从环境变量读取，严禁硬编码在代码或默认参数中。
- **SQL 安全**：所有数据库查询必须使用参数化绑定（SQLAlchemy 参数绑定），严禁使用 f-string 直接拼接用户输入生成 SQL。
- **统一错误处理与留痕**：MCP 工具遇到外部服务（如 LightRAG 或数据库）超时/异常时，必须捕获并返回结构化的可读错误提示，不得将原始堆栈直接裸露给终端对话界面，同时确保异常调用也写入 `audit_logs`。

## 5. AI 提交代码前自检清单

每次完成代码编写后，必须主动完成以下检查：

1. 是否误改了本次任务范围之外的其他人负责的文件？
2. 是否存在硬编码的 IP、密钥、外网 CDN 链接或兜底假数据？
3. 新增/修改的公式或查表逻辑是否能通过最小样例自测且无语法/导入错误？
