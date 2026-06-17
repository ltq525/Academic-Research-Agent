# Academic Research Agent

Academic Research Agent 是一个面向学术与专题调研场景的本地研究助手。它通过 FastAPI 后端接收研究问题，使用 Agent 工作流完成任务拆解、网页检索、证据整理、阶段性总结和最终报告生成，并通过 Vue 前端以流式方式展示研究进度、来源、工具调用和 Markdown 报告。

项目适合用于论文选题调研、技术趋势分析、资料梳理和可追溯的研究报告生成。它强调本地可运行、搜索增强、过程透明和笔记留存，也可作为 Agent 工作流、搜索工具和前后端流式通信的参考实现。

## 功能概览

- 研究问题拆解：自动把一个复杂问题拆成 3 到 5 个互补的研究任务。
- 多搜索后端：支持 DuckDuckGo、Tavily、Perplexity、SearXNG 和 advanced/hybrid 搜索模式。
- 搜索增强总结：每个任务先检索来源，再基于来源内容生成可追溯的任务摘要。
- 流式执行反馈：前端通过 Server-Sent Events 实时显示任务状态、来源更新和摘要增量。
- 工具调用追踪：后端记录 Agent 对 `note` 工具的调用，并把调用参数、结果和笔记路径推送给前端。
- 研究笔记落盘：任务状态和最终报告会写入 `backend/notes`，便于追踪研究过程。
- Markdown 报告：最终报告包含背景概览、核心洞见、证据数据、风险挑战和参考来源。
- 本地模型友好：支持 Ollama、LM Studio，也支持自定义 OpenAI 兼容接口。

## 项目分析

Academic Research Agent 是一个端到端的本地研究工作台，整体分为三层：

1. 前端展示层：Vue 3 单页应用，负责研究主题输入、SSE 流式进度展示、任务看板、Markdown 摘要和最终报告渲染。
2. 后端编排层：FastAPI 提供同步和流式研究接口，`DeepResearchAgent` 保持公开入口兼容，实际工作流由 LangGraph 驱动。
3. Agent 能力层：StartAgent 本地框架提供 LLM 封装、工具注册、搜索工具、笔记工具和工具调用追踪能力。

核心业务链路是：用户提交研究问题，后端规划多个子任务，LangGraph 将子任务并行 fan-out 到独立 `run_task` 分支执行搜索、证据整理和总结，所有分支 fan-in 后生成最终 Markdown 报告，并通过 SSE 实时推送给前端。

项目当前适合用于个人或小团队的本地研究辅助、学术资料初筛、技术报告草拟、Agent 工作流验证和 LangGraph 编排示例。它已经具备可运行的完整链路，但在权限、持久化 checkpoint、生产级队列、E2E 测试和部署自动化方面仍保留扩展空间。

## 技术栈

后端：

- Python 3.10+
- FastAPI
- Uvicorn
- Pydantic
- LangGraph
- StartAgent
- OpenAI 兼容 LLM Client
- Tavily / DDGS / Requests
- Loguru
- uv

前端：

- Vue 3
- TypeScript
- Vite
- Fetch / Server-Sent Events
- Markdown-it
- Vitest / Vue Test Utils

## 项目结构

```text
.
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── .env.example
│   ├── docs/
│   │   └── langgraph_migration.md
│   ├── notes/
│   │   ├── notes_index.json
│   │   └── note_*.md
│   ├── tests/
│   │   ├── test_graph_routes.py
│   │   ├── test_graph_runner.py
│   │   └── test_search_dispatch.py
│   └── src/
│       ├── main.py
│       ├── agent.py
│       ├── config.py
│       ├── models.py
│       ├── prompts.py
│       ├── utils.py
│       ├── graph/
│       │   ├── state.py
│       │   ├── routes.py
│       │   ├── nodes.py
│       │   └── runner.py
│       ├── services/
│       │   ├── planner.py
│       │   ├── search.py
│       │   ├── summarizer.py
│       │   ├── reporter.py
│       │   ├── notes.py
│       │   ├── text_processing.py
│       │   └── tool_events.py
│       └── start_agent/
│           ├── agents/
│           ├── core/
│           ├── tools/
│           ├── memory/
│           ├── protocols/
│           ├── evaluation/
│           └── rl/
└── frontend/
    ├── docs/
    │   └── frontend_improvement.md
    ├── package.json
    ├── vite.config.ts
    ├── .env.local
    └── src/
        ├── App.vue
        ├── main.ts
        ├── style.css
        ├── components/
        │   ├── common/
        │   └── research/
        ├── composables/
        ├── constants/
        ├── services/
        ├── types/
        ├── utils/
        └── __tests__/
```

## 系统结构图

```mermaid
flowchart LR
    User["用户"] --> Frontend["前端界面"]
    Frontend -->|"HTTP / SSE"| Backend["后端 API"]
    Backend --> Workflow["研究工作流"]
    Workflow --> Agents["Agent 能力层"]
    Agents --> Search["搜索服务"]
    Agents --> Notes["笔记存储"]
    Workflow --> Frontend
```

## 代码结构图

```mermaid
flowchart TB
    subgraph Backend["后端"]
        API["API 层"]
        Orchestrator["工作流编排层"]
        Services["业务服务层"]
        AgentRuntime["Agent Action"]
        Storage["本地笔记与运行产物"]
        BackendTests["后端测试"]
    end

    subgraph Frontend["前端"]
        Pages["页面编排"]
        UI["UI 组件"]
        State["交互状态管理"]
        Client["接口与流式事件"]
        FrontendTests["前端测试"]
    end

    Pages --> UI
    Pages --> State
    State --> Client
    Client --> API
    API --> Orchestrator
    Orchestrator --> Services
    Services --> AgentRuntime
    Services --> Storage
    BackendTests --> Orchestrator
    FrontendTests --> UI
```

## 核心工作流

一次完整研究请求的执行过程如下：

1. 用户在前端输入研究主题，并选择搜索后端。
2. 前端调用后端 `POST /research/stream`。
3. 后端读取环境配置，创建 `DeepResearchAgent`。
4. 规划 Agent 根据主题生成 TODO 任务列表。
5. 每个任务进入并发执行流程：
   - 调用搜索工具检索网页来源。
   - 整理来源摘要和上下文。
   - 调用总结 Agent 生成任务摘要。
   - 调用 `note` 工具同步任务笔记。
6. 报告 Agent 汇总所有任务摘要和来源，生成最终 Markdown 报告。
7. 最终报告写入 `backend/notes`，并通过 SSE 推给前端。

端到端时序图：

```mermaid
sequenceDiagram
    participant U as 用户
    participant FE as Vue 前端
    participant API as FastAPI
    participant G as LangGraph
    participant P as 规划 Agent
    participant T as 并行子任务 Agent
    participant S as 搜索工具
    participant R as 报告 Agent
    participant N as 笔记系统

    U->>FE: 输入研究主题并提交
    FE->>API: POST /research/stream
    API->>G: 创建 ResearchGraphRunner
    G->>FE: SSE status 初始化
    G->>P: 生成 TODO 任务列表
    P-->>G: 3-5 个研究子任务
    G->>FE: SSE todo_list
    par 子任务 1..N 并行
        G->>T: Send(run_task)
        T->>FE: SSE task_status in_progress
        T->>S: 检索网页来源
        S-->>T: 搜索结果 / notices
        T->>FE: SSE sources
        T->>T: 基于来源生成 Markdown 总结
        T->>FE: SSE task_summary_chunk
        T->>N: 写入或更新任务笔记
        T->>FE: SSE tool_call / completed
    end
    G->>R: 汇总所有任务摘要和来源
    R-->>G: 最终 Markdown 报告
    G->>N: 保存最终报告笔记
    G->>FE: SSE final_report + done
    FE->>U: 展示任务总结和最终报告
```

## LangGraph 工作流

后端研究编排已迁移为 LangGraph Graph API，相关代码位于 `backend/src/graph`：

| 文件 | 说明 |
| --- | --- |
| `state.py` | 可序列化的 `ResearchGraphState` |
| `routes.py` | 条件边路由函数 |
| `nodes.py` | 依赖注入的节点实现 |
| `runner.py` | 图构建、同步运行、流式运行和 checkpoint 配置 |

工作流图：

```mermaid
flowchart TD
    START([START]) --> validate_input
    validate_input --> plan_tasks
    plan_tasks --> prepare_tasks
    plan_tasks --> create_fallback_task
    create_fallback_task --> prepare_tasks
    prepare_tasks -->|"fan-out each task"| run_task
    prepare_tasks --> generate_report
    run_task -->|"fan-in completed results"| generate_report
    generate_report --> persist_report
    persist_report --> END([END])
```

`DeepResearchAgent.run` 与 `DeepResearchAgent.run_stream` 仍保留原公开接口，但内部委托给 `ResearchGraphRunner`。规划后的子任务通过 LangGraph `Send` 并行 fan-out 到 `run_task` 分支执行，完成后再 fan-in 生成最终报告。流式接口继续使用前端兼容的 SSE 事件名称与字段。

详细迁移说明见 `backend/docs/langgraph_migration.md`。

## 后端说明

### 入口文件

`backend/src/main.py` 是 FastAPI 入口，主要接口包括：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/healthz` | 健康检查 |
| `POST` | `/research` | 同步研究接口，返回完整报告 |
| `POST` | `/research/stream` | 流式研究接口，前端主要使用它 |

### 研究编排

`backend/src/agent.py` 中的 `DeepResearchAgent` 是核心编排器，负责：

- 初始化 LLM。
- 初始化笔记工具和工具注册表。
- 创建规划、总结和报告 Agent。
- 管理任务并发执行。
- 收集工具调用事件。
- 写入最终研究报告笔记。

### 服务模块

| 文件 | 职责 |
| --- | --- |
| `services/planner.py` | 将研究主题解析为结构化 TODO 任务 |
| `services/search.py` | 调用 StartAgent `SearchTool` 执行网页搜索 |
| `services/summarizer.py` | 为单个任务生成同步或流式摘要 |
| `services/reporter.py` | 汇总任务结果，生成最终报告 |
| `services/notes.py` | 生成 Agent 使用 note 工具的提示指引 |
| `services/tool_events.py` | 记录工具调用，并生成前端可消费的事件 |
| `services/text_processing.py` | 清理模型输出中的工具调用标记 |

### StartAgent 框架

`backend/src/start_agent` 内置了一套 Agent 框架源码，当前项目主要使用：

- `StartAgentLLM`：OpenAI 兼容的大模型调用封装。
- `ToolAwareSimpleAgent`：支持工具调用追踪的 Agent。
- `ToolRegistry`：工具注册表。
- `SearchTool`：多后端搜索工具。
- `NoteTool`：本地 Markdown 笔记工具。

该目录还包含更完整的能力，例如 ReAct Agent、Plan-and-Solve Agent、Memory、RAG、MCP、A2A、ANP、BFCL/GAIA 评测和 RL 训练工具。

## 前端说明

前端是一个 Vue 单页应用，入口为 `frontend/src/main.ts`，主页面为 `frontend/src/App.vue`。

页面状态分为两个阶段：

- 初始状态：居中输入研究主题和搜索引擎选项。
- 研究状态：切换为左右分栏。
  - 左侧显示研究主题、搜索后端和总体进度。
  - 右侧显示流程日志、任务列表、任务来源、任务摘要、工具调用记录和最终报告。

`frontend/src/services/api.ts` 封装了 `/research/stream` 调用，并负责解析 SSE 数据流。

### 前端改造后的结构

前端已从单个大型 `App.vue` 拆分为页面编排、流程状态、类型、工具函数和可复用组件：

| 路径 | 说明 |
| --- | --- |
| `frontend/src/App.vue` | 页面编排层 |
| `frontend/src/composables/useResearchWorkflow.ts` | 研究流程状态、SSE 事件处理、取消和重试 |
| `frontend/src/types/research.ts` | 研究任务、来源、工具调用和流式事件类型 |
| `frontend/src/constants/research.ts` | 搜索选项、任务状态标签、日志上限 |
| `frontend/src/utils/research.ts` | 来源解析、工具结果格式化、任务查找等纯函数 |
| `frontend/src/components/common` | `EmptyState`、`ErrorState`、`LoadingState`、`StatusTag`、`CopyButton`、`MarkdownRenderer` |
| `frontend/src/components/research` | 研究表单、侧栏、状态栏、任务列表、任务详情、来源、摘要、工具调用、报告 |

全局样式变量集中在 `frontend/src/style.css`，包括颜色、间距、圆角、阴影、焦点状态和动画降级。详细说明见 `frontend/docs/frontend_improvement.md`。

前端会处理以下后端事件：

| 事件类型 | 说明 |
| --- | --- |
| `status` | 流程状态提示 |
| `todo_list` | 任务清单 |
| `task_status` | 单个任务状态 |
| `sources` | 来源更新 |
| `task_summary_chunk` | 任务摘要流式片段 |
| `tool_call` | 工具调用记录 |
| `report_note` | 最终报告笔记信息 |
| `final_report` | 最终报告 |
| `done` | 流程完成 |
| `error` | 错误信息 |

## 环境变量

后端环境变量参考 `backend/.env.example`。首次运行时可以复制一份：

```bash
cd backend
cp .env.example .env
```

常用配置如下：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SEARCH_API` | `advanced` | 搜索后端，可选 `advanced`、`duckduckgo`、`tavily`、`perplexity`、`searxng` |
| `LLM_PROVIDER` | `ollama` | LLM 提供商，可选 `ollama`、`lmstudio`、`custom` 等 |
| `LLM_MODEL_ID` | 空 | 模型名称 |
| `LLM_API_KEY` | 空 | API Key |
| `LLM_BASE_URL` | 空 | OpenAI 兼容接口地址 |
| `LOCAL_LLM` | `llama3.2` | 本地模型名称 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 服务地址 |
| `LMSTUDIO_BASE_URL` | `http://localhost:1234/v1` | LM Studio OpenAI 兼容接口地址 |
| `MAX_WEB_RESEARCH_LOOPS` | `3` | 最大研究循环数 |
| `FETCH_FULL_PAGE` | `True` | 是否抓取搜索结果页面全文 |
| `ENABLE_NOTES` | `True` | 是否启用本地笔记 |
| `NOTES_WORKSPACE` | `./notes` | 笔记目录 |
| `CORS_ORIGINS` | 示例值 | CORS 来源配置 |
| `MAX_TASK_RETRIES` | `2` | 搜索和总结节点的最大重试次数 |
| `ENABLE_CHECKPOINT` | `False` | 是否启用 LangGraph 内存 checkpoint |
| `ENABLE_HUMAN_REVIEW` | `False` | 人工审核 interrupt 预留开关 |

前端可在 `frontend/.env.local` 中配置后端地址：

```bash
VITE_API_BASE_URL=http://localhost:8000
```

## 快速开始

### 1. 启动后端

```bash
cd backend
uv sync
uv run python src/main.py
```

如果使用本机 conda 环境，也可以先激活环境再运行：

```bash
cd backend
conda activate deepresearch
python src/main.py
```

默认后端地址：

```text
http://localhost:8000
```

健康检查：

```bash
curl http://localhost:8000/healthz
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

默认前端地址：

```text
http://localhost:5174
```

前端测试：

```bash
cd frontend
npm run test
```

前端构建：

```bash
cd frontend
npm run build
```

### 3. 开始研究

打开前端页面，输入研究主题，例如：

```text
探索多模态模型在 2026 年的关键突破
```

点击“开始研究”后，前端会实时展示任务规划、搜索来源、任务摘要和最终报告。

## API 示例

### 同步研究

```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "探索 Agent 应用在 2026 年的突破",
    "search_api": "duckduckgo"
  }'
```

响应结构：

```json
{
  "report_markdown": "...",
  "todo_items": [
    {
      "id": 1,
      "title": "...",
      "intent": "...",
      "query": "...",
      "status": "completed",
      "summary": "...",
      "sources_summary": "...",
      "note_id": "...",
      "note_path": "..."
    }
  ]
}
```

### 流式研究

```bash
curl -N -X POST http://localhost:8000/research/stream \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "topic": "探索 Agent 应用在 2026 年的突破",
    "search_api": "duckduckgo"
  }'
```

服务端会持续返回 SSE 格式数据：

```text
data: {"type":"status","message":"初始化研究流程"}

data: {"type":"todo_list","tasks":[...]}

data: {"type":"task_summary_chunk","task_id":1,"content":"..."}

data: {"type":"final_report","report":"..."}

data: {"type":"done"}
```

## 搜索后端说明

项目支持多种搜索后端：

- `advanced`：推荐默认值，会优先使用已配置的 Tavily/SerpApi 等后端，再回退到通用搜索。
- `duckduckgo`：适合本地快速验证，但可能因为限流、地区网络或查询词导致 `No results found`。
- `tavily`：需要配置 `TAVILY_API_KEY`，适合结构化研究搜索。
- `perplexity`：需要配置 `PERPLEXITY_API_KEY`。
- `searxng`：可配置 `SEARXNG_URL`，默认可指向本地 SearXNG 服务。

如果某个搜索后端缺少 API Key 或依赖不可用，搜索工具会尝试降级或返回提示信息。

如果运行日志中看到 DuckDuckGo 的 `No results found`，通常不是代码崩溃，而是第三方搜索源没有返回结果或暂时受限。建议：

- 前端搜索引擎选择“沿用后端配置”，避免强制指定 `duckduckgo`。
- 在 `backend/.env` 中使用 `SEARCH_API=advanced` 或 `SEARCH_API=tavily`。
- 修改 `.env` 后重启后端服务，确保新配置生效。

## 笔记系统

研究过程中，Agent 会通过 `NoteTool` 在 `backend/notes` 下创建 Markdown 笔记。

笔记类型主要有两类：

- `task_state`：单个研究任务的状态、来源和摘要。
- `conclusion`：最终研究报告。

`backend/notes/notes_index.json` 维护笔记索引，`note_*.md` 是具体笔记文件。

这些文件属于运行产物。如果希望保持仓库干净，可以在后续加入 `.gitignore` 规则，例如：

```gitignore
backend/notes/
backend/.env
backend/.venv/
frontend/node_modules/
frontend/dist/
**/__pycache__/
.DS_Store
```

## 常见问题

### 后端启动时报 API Key 或 base_url 缺失

检查 `backend/.env` 中的 LLM 配置。如果使用 Ollama，可参考：

```bash
LLM_PROVIDER=ollama
LOCAL_LLM=llama3.2
OLLAMA_BASE_URL=http://localhost:11434
```

如果使用自定义 OpenAI 兼容接口，可参考：

```bash
LLM_PROVIDER=custom
LLM_MODEL_ID=your-model-name
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://your-openai-compatible-endpoint/v1
```

### 前端请求失败

确认：

- 后端是否已启动在 `http://localhost:8000`。
- `frontend/.env.local` 中的 `VITE_API_BASE_URL` 是否正确。
- 浏览器控制台是否有 CORS 或网络错误。

### 搜索没有结果

可能原因：

- 当前网络无法访问搜索后端。
- 搜索后端缺少 API Key。
- DuckDuckGo 等免费搜索源触发限流。
- `FETCH_FULL_PAGE=True` 时，部分网页抓取失败。

可以尝试切换搜索后端，或先关闭全文抓取：

```bash
FETCH_FULL_PAGE=False
```

### 前端页面过大不好维护

前端已经完成第一轮拆分。`frontend/src/App.vue` 现在只负责页面编排，核心流程在 `useResearchWorkflow.ts`，业务展示组件位于 `frontend/src/components/research`，公共反馈组件位于 `frontend/src/components/common`。

如果后续新增页面，建议先引入 Vue Router，再新增 `src/pages`；如果只是新增研究工作台中的区块，优先放在 `components/research` 并为交互行为补充组件测试。

## 开发建议

- 为后端补充 `README.md` 或调整 `backend/pyproject.toml` 中的 `readme` 字段，避免打包时找不到说明文件。
- 持续维护根目录与子项目 `.gitignore`，避免 `.env`、`.venv`、`node_modules`、`__pycache__` 和运行笔记进入仓库。
- 为 `services/planner.py`、`services/text_processing.py`、`services/tool_events.py` 增加单元测试。
- 为 `/research/stream` 增加集成测试，覆盖主要 SSE 事件顺序。
- 为前端补充浏览器级 E2E 测试，覆盖研究提交、SSE 事件渲染、Markdown 展示和移动端断点。
- 保持 `backend/src/start_agent` 本地源码与后端应用层导入一致，避免本地源码和外部包版本混用造成行为差异。

## 测试与验证

当前新增的 LangGraph 工作流测试位于 `backend/tests`。推荐命令：

```bash
python -m pytest backend/tests
python -m ruff check backend/src/graph backend/tests
cd frontend && npm run build
```

前端新增 Vitest 测试位于 `frontend/src/__tests__`：

```bash
cd frontend
npm run test
npm run build
```

全量 `ruff check backend/src backend/tests` 目前会被既有源码中的 docstring、import 排序和 typing 风格问题阻塞；新增 `graph` 与 `tests` 目录已单独通过 ruff。

## 当前状态

该项目已经具备完整的端到端研究流程，当前定位是可本地运行的研究助手：

- 能运行完整研究链路。
- 能通过 SSE 进行流式展示。
- 能用 LangGraph 并行执行规划出的子任务。
- 能保存研究笔记。
- 已补充后端 LangGraph 测试和前端 Vitest 测试。
- 已补充根目录和子项目忽略规则，避免本地密钥、依赖目录、缓存和运行笔记误提交。
- 前端已经拆分为组件、composable、types、utils 和 services。
- 尚缺少生产级权限体系、持久化 checkpoint、队列化任务调度和浏览器级 E2E 测试。

## License

This project is licensed under the MIT License. See [LICENSE](./LICENSE) for details.
