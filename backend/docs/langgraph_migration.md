# LangGraph 迁移说明

本项目已将后端研究编排迁移为 LangGraph 工作流。迁移目标是让任务规划、搜索、总结、报告生成、异常分支和重试路径更清晰，同时保留现有 FastAPI 接口、前端 SSE 事件和 StartAgent 工具调用语义。

## 改造前后差异

改造前：

- `DeepResearchAgent.run` 手写同步流程。
- `DeepResearchAgent.run_stream` 使用 `threading.Thread` 和 `Queue` 手动并发执行任务。
- 搜索无结果、任务失败、工具事件、报告持久化等分支散落在 `_execute_task` 和 worker 内部。
- 没有显式 checkpoint、`thread_id`、节点级结构化日志或可测试路由函数。

改造后：

- `DeepResearchAgent.run` 和 `run_stream` 委托给 `ResearchGraphRunner`。
- `backend/src/graph` 中定义 State、Node、Route 和 Runner。
- 正常路径、fallback、搜索重试、总结重试、任务跳过和任务失败都通过条件边表达。
- `run_stream` 使用 LangGraph `custom` stream 输出兼容 SSE 事件。
- `ENABLE_CHECKPOINT=True` 时启用 `InMemorySaver`，并通过 `thread_id` 区分会话。
- 规划后的子任务通过 LangGraph `Send` fan-out 到 `run_task` 分支并行执行，所有分支完成后 fan-in 到报告节点。

## 工作流图

```mermaid
flowchart TD
    START([START]) --> validate_input
    validate_input -->|valid| plan_tasks
    validate_input -->|unsupported| unsupported_end
    plan_tasks -->|has tasks| prepare_tasks
    plan_tasks -->|no tasks| create_fallback_task
    create_fallback_task --> prepare_tasks
    prepare_tasks -->|fan-out task 1..N| run_task
    prepare_tasks -->|no tasks| generate_report
    run_task -->|search + retry + summarize + retry| run_task_done["completed_task_results reducer"]
    run_task_done -->|fan-in| generate_report
    generate_report --> persist_report
    persist_report --> END([END])
    unsupported_end --> END
```

## State 字段

State 定义在 `backend/src/graph/state.py`，只保存可序列化数据：

| 字段 | 说明 |
| --- | --- |
| `thread_id` | LangGraph 会话 ID |
| `research_topic` | 用户研究主题 |
| `search_api` | 搜索后端 |
| `max_task_retries` | 搜索/总结节点最大重试次数 |
| `streaming` | 是否处于流式请求 |
| `todo_items` | 任务列表，使用 dict 表示 |
| `task_payload` | 并行分支中的单个任务载荷 |
| `completed_task_results` | 并行分支完成后的任务结果，通过 reducer 合并 |
| `current_task_index` | 当前任务下标 |
| `current_task_id` | 当前任务 ID |
| `current_step` | 前端展示步骤 |
| `current_context` | 当前任务格式化研究上下文 |
| `current_sources_summary` | 当前任务来源摘要 |
| `current_backend` | 当前搜索后端 |
| `current_error` | 当前节点错误 |
| `current_summary` | 当前任务总结 |
| `current_search_has_results` | 当前搜索是否有有效结果 |
| `web_research_results` | 已完成任务上下文 |
| `sources_gathered` | 已完成任务来源摘要 |
| `research_loop_count` | 搜索循环计数 |
| `report_markdown` | 最终报告 |
| `report_note_id` | 报告笔记 ID |
| `report_note_path` | 报告笔记路径 |
| `events` | 节点产生的事件快照 |
| `errors` | 错误记录 |
| `retry_counts` | 各阶段重试计数 |
| `unsupported_reason` | 不支持输入的原因 |

LLM、工具实例、客户端、锁、队列、线程和数据库连接不进入 State，而是通过 `ResearchGraphRunner` 和 `ResearchGraphNodes` 注入。

## Node 职责

| Node | 职责 |
| --- | --- |
| `validate_input` | 校验研究主题并发出初始化事件 |
| `plan_tasks` | 调用 `PlanningService` 生成任务 |
| `create_fallback_task` | 规划失败时生成默认任务 |
| `prepare_tasks` | 标准化任务并发出 `todo_list` |
| `run_task` | 单个并行分支内执行搜索、来源整理、总结、重试和任务状态事件 |
| `generate_report` | 汇总任务生成最终报告 |
| `persist_report` | 写入报告笔记并发出 `final_report`、`done` |
| `unsupported_end` | 不支持输入时结束 |

`mark_task_in_progress`、`search_task`、`retry_search`、`prepare_context`、`summarize_task`、`retry_summary`、`mark_task_completed`、`mark_task_skipped` 和 `mark_task_failed` 仍保留在代码中，便于兼容旧单步逻辑和后续更细粒度测试；生产图路径当前使用 `run_task` 作为分支局部节点，以避免并行分支互相覆盖 `current_*` 状态。

## 配置项

新增配置：

```bash
MAX_TASK_RETRIES=2
ENABLE_CHECKPOINT=False
ENABLE_HUMAN_REVIEW=False
```

`ENABLE_HUMAN_REVIEW` 当前是预留开关。后续可在 `persist_report` 或高风险工具节点前接入 LangGraph interrupt。

## 本地运行

后端：

```bash
cd backend
/Users/liutingquan/miniconda3/envs/deepresearch/bin/python src/main.py
```

前端：

```bash
cd frontend
npm run dev
```

## 测试命令

```bash
/Users/liutingquan/miniconda3/envs/deepresearch/bin/python -m pytest backend/tests
/Users/liutingquan/miniconda3/envs/deepresearch/bin/python -m ruff check backend/src/graph backend/tests
npm run build
```

全量 ruff 目前会被既有代码中的 docstring、import 排序和 typing 风格问题阻塞。新增 `graph` 与 `tests` 目录已通过 ruff。

## 如何增加新工具

1. 在 StartAgent 工具系统中实现或注册工具。
2. 在 `DeepResearchAgent.__init__` 中加入 `ToolRegistry`。
3. 如工具有副作用，优先设计 dry-run 或人工审核节点。
4. 通过 `ToolCallTracker` 记录工具调用，保持前端 `tool_call` 事件兼容。

## 如何增加新节点或路由

1. 在 `backend/src/graph/nodes.py` 中新增节点方法。
2. 在 `backend/src/graph/routes.py` 中新增命名路由函数。
3. 在 `ResearchGraphRunner._build_graph` 中接入节点和条件边。
4. 为节点正常路径、异常路径和路由函数补测试。

## 持久化、Streaming 与人工审核

- 持久化：当前使用 `InMemorySaver`，由 `ENABLE_CHECKPOINT=True` 启用。生产环境可替换为 SQLite/Postgres checkpointer。
- Streaming：`run_stream` 使用 LangGraph `custom` stream，继续输出前端兼容事件。
- 人工审核：建议在 `persist_report` 和未来的高风险工具节点前使用 LangGraph interrupt，恢复时复用 `thread_id`，并确保副作用节点幂等。

## 已知限制

- 第一版任务执行是顺序循环，不再使用旧实现中的线程并发。
- `current_context` 可能包含较长格式化来源文本；如果启用持久化 checkpoint，应考虑进一步压缩。
- `ENABLE_HUMAN_REVIEW` 目前是预留开关，尚未启用 interrupt。
- 第一版迁移保留了前端 SSE 事件协议，后续改事件字段时需要同步更新前端解析和组件测试。
