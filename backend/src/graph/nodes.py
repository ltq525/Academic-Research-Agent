"""LangGraph node implementations for the deep research workflow."""

# ruff: noqa: D102, D107

from __future__ import annotations

import logging
import re
import time
from pathlib import Path
from typing import Any, Callable, Iterable, cast

from langgraph.config import get_stream_writer

from config import Configuration
from models import SummaryState, TodoItem
from services.planner import PlanningService
from services.reporter import ReportingService
from services.search import dispatch_search, prepare_research_context
from services.summarizer import SummarizationService
from services.tool_events import ToolCallTracker

from .state import ResearchGraphState

logger = logging.getLogger(__name__)


class ResearchGraphNodes:
    """Dependency-injected node collection used by the LangGraph runner."""

    def __init__(
        self,
        *,
        config: Configuration,
        planner: PlanningService,
        summarizer: SummarizationService,
        reporting: ReportingService,
        tool_tracker: ToolCallTracker,
        note_tool: Any | None,
    ) -> None:
        self.config = config
        self.planner = planner
        self.summarizer = summarizer
        self.reporting = reporting
        self.tool_tracker = tool_tracker
        self.note_tool = note_tool

    def validate_input(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("validate_input", state, self._validate_input)

    def plan_tasks(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("plan_tasks", state, self._plan_tasks)

    def create_fallback_task(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("create_fallback_task", state, self._create_fallback_task)

    def prepare_tasks(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("prepare_tasks", state, self._prepare_tasks)

    def mark_task_in_progress(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("mark_task_in_progress", state, self._mark_task_in_progress)

    def search_task(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("search_task", state, self._search_task)

    def retry_search(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("retry_search", state, self._retry_search)

    def prepare_context(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("prepare_context", state, self._prepare_context)

    def summarize_task(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("summarize_task", state, self._summarize_task)

    def retry_summary(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("retry_summary", state, self._retry_summary)

    def mark_task_completed(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("mark_task_completed", state, self._mark_task_completed)

    def mark_task_skipped(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("mark_task_skipped", state, self._mark_task_skipped)

    def mark_task_failed(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("mark_task_failed", state, self._mark_task_failed)

    def run_task(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("run_task", state, self._run_task)

    def generate_report(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("generate_report", state, self._generate_report)

    def persist_report(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("persist_report", state, self._persist_report)

    def unsupported_end(self, state: ResearchGraphState) -> dict[str, Any]:
        return self._run_node("unsupported_end", state, self._unsupported_end)

    # ------------------------------------------------------------------
    # Node bodies
    # ------------------------------------------------------------------
    def _validate_input(self, state: ResearchGraphState) -> dict[str, Any]:
        topic = str(state.get("research_topic") or "").strip()
        if not topic:
            reason = "研究主题不能为空"
            event = self._emit({"type": "error", "detail": reason})
            return {
                "research_topic": topic,
                "unsupported_reason": reason,
                "events": [event],
                "errors": [_error_payload("validation", reason)],
            }

        event = self._emit({"type": "status", "message": "初始化研究流程"})
        return {"research_topic": topic, "unsupported_reason": None, "events": [event]}

    def _plan_tasks(self, state: ResearchGraphState) -> dict[str, Any]:
        summary_state = self._to_summary_state(state)
        todo_items = self.planner.plan_todo_list(summary_state)
        tool_events, task_dicts = self._drain_tool_events(summary_state, step=0)
        events = self._emit_many(tool_events)

        return {
            "todo_items": [_task_to_dict(task) for task in todo_items] or task_dicts,
            "events": events,
            "current_task_index": 0,
            "current_error": None,
        }

    def _create_fallback_task(self, state: ResearchGraphState) -> dict[str, Any]:
        summary_state = self._to_summary_state(state)
        task = self.planner.create_fallback_task(summary_state)
        return {"todo_items": [_task_to_dict(task)], "current_task_index": 0}

    def _prepare_tasks(self, state: ResearchGraphState) -> dict[str, Any]:
        tasks = [_normalize_task(item, index + 1) for index, item in enumerate(state.get("todo_items") or [])]
        for index, task in enumerate(tasks, start=1):
            task["stream_token"] = f"task_{task['id']}"
            task.setdefault("status", "pending")

        event = self._emit(
            {
                "type": "todo_list",
                "tasks": tasks,
                "step": 0,
            }
        )
        return {"todo_items": tasks, "events": [event], "current_task_index": 0}

    def _mark_task_in_progress(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        task["status"] = "in_progress"
        task["summary"] = None
        task["sources_summary"] = None
        task["notices"] = []
        tasks = self._replace_current_task(state, task)
        step = self._current_step(state)
        event = self._emit(
            {
                "type": "task_status",
                "task_id": task["id"],
                "status": "in_progress",
                "title": task["title"],
                "intent": task["intent"],
                "note_id": task.get("note_id"),
                "note_path": task.get("note_path"),
                "step": step,
                "stream_token": task.get("stream_token"),
            }
        )

        return {
            "todo_items": tasks,
            "current_task_id": task["id"],
            "current_step": step,
            "current_context": None,
            "current_sources_summary": None,
            "current_backend": None,
            "current_summary": None,
            "current_search_has_results": False,
            "current_error": None,
            "events": [event],
        }

    def _search_task(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        try:
            search_result, notices, answer_text, backend = dispatch_search(
                str(task.get("query") or state.get("research_topic") or ""),
                self.config,
                int(state.get("research_loop_count") or 0),
            )
        except Exception as exc:
            retry_counts = _increment_retry(state, "search")
            error = _error_payload("search", str(exc), exc)
            return {
                "current_error": error,
                "errors": [error],
                "retry_counts": retry_counts,
                "current_search_has_results": False,
            }

        task["notices"] = list(notices or [])
        tasks = self._replace_current_task(state, task)

        events: list[dict[str, Any]] = []
        for event in self._drain_tool_events_for_dict_tasks(tasks, step=self._current_step(state)):
            events.append(event)
        for notice in notices or []:
            if notice:
                events.append(
                    self._emit(
                        {
                            "type": "status",
                            "message": notice,
                            "task_id": task["id"],
                            "step": self._current_step(state),
                            "stream_token": task.get("stream_token"),
                        }
                    )
                )

        has_results = bool(search_result and search_result.get("results"))
        sources_summary = ""
        context = ""
        if has_results:
            sources_summary, context = prepare_research_context(search_result, answer_text, self.config)

        return {
            "todo_items": tasks,
            "current_context": context,
            "current_sources_summary": sources_summary,
            "current_backend": backend,
            "current_error": None,
            "current_search_has_results": has_results,
            "events": events,
        }

    def _retry_search(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        retry_key = _retry_key(state, "search")
        retry_count = int((state.get("retry_counts") or {}).get(retry_key, 0))
        event = self._emit(
            {
                "type": "status",
                "message": f"搜索失败，正在重试第 {retry_count} 次",
                "task_id": task.get("id") if task else None,
                "step": self._current_step(state),
                "stream_token": task.get("stream_token") if task else None,
            }
        )
        return {"current_error": None, "events": [event]}

    def _prepare_context(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        sources_summary = state.get("current_sources_summary") or ""
        context = state.get("current_context") or ""
        backend = state.get("current_backend") or ""

        task["sources_summary"] = sources_summary
        tasks = self._replace_current_task(state, task)
        event = self._emit(
            {
                "type": "sources",
                "task_id": task["id"],
                "latest_sources": sources_summary,
                "raw_context": context,
                "step": self._current_step(state),
                "backend": backend,
                "note_id": task.get("note_id"),
                "note_path": task.get("note_path"),
                "stream_token": task.get("stream_token"),
            }
        )
        return {
            "todo_items": tasks,
            "web_research_results": [context],
            "sources_gathered": [sources_summary],
            "research_loop_count": int(state.get("research_loop_count") or 0) + 1,
            "events": [event],
        }

    def _summarize_task(self, state: ResearchGraphState) -> dict[str, Any]:
        task_dict = self._current_task(state)
        if not task_dict:
            return {}

        summary_state = self._to_summary_state(state)
        task = _dict_to_task(task_dict)
        context = state.get("current_context") or ""

        try:
            if state.get("streaming"):
                summary_text = self._stream_summary(summary_state, task, context, state)
            else:
                summary_text = self.summarizer.summarize_task(summary_state, task, context)
            tool_events, task_dicts = self._drain_tool_events(summary_state, step=self._current_step(state))
        except Exception as exc:
            retry_counts = _increment_retry(state, "summary")
            error = _error_payload("summary", str(exc), exc)
            return {
                "current_error": error,
                "errors": [error],
                "retry_counts": retry_counts,
            }

        return {
            "current_summary": summary_text.strip() if summary_text else "暂无可用信息",
            "current_error": None,
            "todo_items": task_dicts,
            "events": self._emit_many(tool_events),
        }

    def _retry_summary(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        retry_key = _retry_key(state, "summary")
        retry_count = int((state.get("retry_counts") or {}).get(retry_key, 0))
        event = self._emit(
            {
                "type": "status",
                "message": f"任务总结失败，正在重试第 {retry_count} 次",
                "task_id": task.get("id") if task else None,
                "step": self._current_step(state),
                "stream_token": task.get("stream_token") if task else None,
            }
        )
        return {"current_error": None, "events": [event]}

    def _mark_task_completed(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        task["summary"] = state.get("current_summary") or "暂无可用信息"
        task["status"] = "completed"
        tasks = self._replace_current_task(state, task)
        event = self._emit(
            {
                "type": "task_status",
                "task_id": task["id"],
                "status": "completed",
                "summary": task["summary"],
                "sources_summary": task.get("sources_summary"),
                "note_id": task.get("note_id"),
                "note_path": task.get("note_path"),
                "step": self._current_step(state),
                "stream_token": task.get("stream_token"),
            }
        )
        return {
            "todo_items": tasks,
            "current_task_index": int(state.get("current_task_index") or 0) + 1,
            "events": [event],
        }

    def _mark_task_skipped(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        task["status"] = "skipped"
        tasks = self._replace_current_task(state, task)
        event = self._emit(
            {
                "type": "task_status",
                "task_id": task["id"],
                "status": "skipped",
                "title": task["title"],
                "intent": task["intent"],
                "note_id": task.get("note_id"),
                "note_path": task.get("note_path"),
                "step": self._current_step(state),
                "stream_token": task.get("stream_token"),
            }
        )
        return {
            "todo_items": tasks,
            "current_task_index": int(state.get("current_task_index") or 0) + 1,
            "events": [event],
        }

    def _mark_task_failed(self, state: ResearchGraphState) -> dict[str, Any]:
        task = self._current_task(state)
        if not task:
            return {}

        error = state.get("current_error") or {}
        task["status"] = "failed"
        task["summary"] = task.get("summary") or "暂无可用信息"
        tasks = self._replace_current_task(state, task)
        event = self._emit(
            {
                "type": "task_status",
                "task_id": task["id"],
                "status": "failed",
                "detail": error.get("message") or "任务执行失败",
                "title": task["title"],
                "intent": task["intent"],
                "note_id": task.get("note_id"),
                "note_path": task.get("note_path"),
                "step": self._current_step(state),
                "stream_token": task.get("stream_token"),
            }
        )
        return {
            "todo_items": tasks,
            "current_task_index": int(state.get("current_task_index") or 0) + 1,
            "current_error": None,
            "events": [event],
        }

    def _run_task(self, state: ResearchGraphState) -> dict[str, Any]:
        task = _normalize_task(dict(state.get("task_payload") or {}), int(state.get("current_step") or 1))
        if not task:
            return {}

        step = int(state.get("current_step") or task.get("id") or 1)
        task["status"] = "in_progress"
        task["summary"] = None
        task["sources_summary"] = None
        task["notices"] = []

        events: list[dict[str, Any]] = [
            self._emit(
                {
                    "type": "task_status",
                    "task_id": task["id"],
                    "status": "in_progress",
                    "title": task["title"],
                    "intent": task["intent"],
                    "note_id": task.get("note_id"),
                    "note_path": task.get("note_path"),
                    "step": step,
                    "stream_token": task.get("stream_token"),
                }
            )
        ]

        max_retries = int(state.get("max_task_retries") or 0)
        search_result: dict[str, Any] | None = None
        notices: list[str] = []
        answer_text: str | None = None
        backend = ""
        search_error: Exception | None = None

        for attempt in range(max_retries + 1):
            try:
                search_result, notices, answer_text, backend = dispatch_search(
                    str(task.get("query") or state.get("research_topic") or ""),
                    self.config,
                    int(state.get("research_loop_count") or 0),
                )
                search_error = None
                break
            except Exception as exc:
                search_error = exc
                if attempt < max_retries:
                    events.append(
                        self._emit(
                            {
                                "type": "status",
                                "message": f"搜索失败，正在重试第 {attempt + 1} 次",
                                "task_id": task["id"],
                                "step": step,
                                "stream_token": task.get("stream_token"),
                            }
                        )
                    )

        if search_error is not None:
            task["status"] = "failed"
            task["summary"] = "暂无可用信息"
            error = _error_payload("search", str(search_error), search_error)
            events.append(
                self._emit(
                    {
                        "type": "task_status",
                        "task_id": task["id"],
                        "status": "failed",
                        "detail": error["message"],
                        "title": task["title"],
                        "intent": task["intent"],
                        "note_id": task.get("note_id"),
                        "note_path": task.get("note_path"),
                        "step": step,
                        "stream_token": task.get("stream_token"),
                    }
                )
            )
            return {"completed_task_results": [task], "errors": [error], "events": events}

        task["notices"] = list(notices or [])
        for notice in notices or []:
            if notice:
                events.append(
                    self._emit(
                        {
                            "type": "status",
                            "message": notice,
                            "task_id": task["id"],
                            "step": step,
                            "stream_token": task.get("stream_token"),
                        }
                    )
                )

        if not search_result or not search_result.get("results"):
            task["status"] = "skipped"
            events.append(
                self._emit(
                    {
                        "type": "task_status",
                        "task_id": task["id"],
                        "status": "skipped",
                        "title": task["title"],
                        "intent": task["intent"],
                        "note_id": task.get("note_id"),
                        "note_path": task.get("note_path"),
                        "step": step,
                        "stream_token": task.get("stream_token"),
                    }
                )
            )
            return {"completed_task_results": [task], "events": events}

        sources_summary, context = prepare_research_context(search_result, answer_text, self.config)
        task["sources_summary"] = sources_summary
        events.append(
            self._emit(
                {
                    "type": "sources",
                    "task_id": task["id"],
                    "latest_sources": sources_summary,
                    "raw_context": context,
                    "step": step,
                    "backend": backend,
                    "note_id": task.get("note_id"),
                    "note_path": task.get("note_path"),
                    "stream_token": task.get("stream_token"),
                }
            )
        )

        summary_state = SummaryState(
            research_topic=state.get("research_topic") or "",
            todo_items=[_dict_to_task(task)],
            web_research_results=[context],
            sources_gathered=[sources_summary],
            research_loop_count=1,
        )
        task_obj = _dict_to_task(task)
        summary_error: Exception | None = None
        summary_text = ""
        tool_start_id = _latest_tool_event_id(self.tool_tracker)

        for attempt in range(max_retries + 1):
            try:
                if state.get("streaming"):
                    summary_text = self._stream_summary_without_drain(summary_state, task_obj, context, step)
                else:
                    summary_text = self.summarizer.summarize_task(summary_state, task_obj, context)
                summary_error = None
                break
            except Exception as exc:
                summary_error = exc
                if attempt < max_retries:
                    events.append(
                        self._emit(
                            {
                                "type": "status",
                                "message": f"任务总结失败，正在重试第 {attempt + 1} 次",
                                "task_id": task["id"],
                                "step": step,
                                "stream_token": task.get("stream_token"),
                            }
                        )
                    )

        tool_events = self._tool_events_since(tool_start_id, task_id=int(task["id"]), step=step)
        events.extend(self._emit_many(tool_events))
        _apply_note_metadata_from_tool_events(task, tool_events)

        if summary_error is not None:
            task["status"] = "failed"
            task["summary"] = task.get("summary") or "暂无可用信息"
            error = _error_payload("summary", str(summary_error), summary_error)
            events.append(
                self._emit(
                    {
                        "type": "task_status",
                        "task_id": task["id"],
                        "status": "failed",
                        "detail": error["message"],
                        "title": task["title"],
                        "intent": task["intent"],
                        "note_id": task.get("note_id"),
                        "note_path": task.get("note_path"),
                        "step": step,
                        "stream_token": task.get("stream_token"),
                    }
                )
            )
            return {
                "completed_task_results": [task],
                "web_research_results": [context],
                "sources_gathered": [sources_summary],
                "errors": [error],
                "events": events,
            }

        task["summary"] = summary_text.strip() if summary_text else "暂无可用信息"
        task["status"] = "completed"
        events.append(
            self._emit(
                {
                    "type": "task_status",
                    "task_id": task["id"],
                    "status": "completed",
                    "summary": task["summary"],
                    "sources_summary": task.get("sources_summary"),
                    "note_id": task.get("note_id"),
                    "note_path": task.get("note_path"),
                    "step": step,
                    "stream_token": task.get("stream_token"),
                }
            )
        )
        return {
            "completed_task_results": [task],
            "web_research_results": [context],
            "sources_gathered": [sources_summary],
            "events": events,
        }

    def _generate_report(self, state: ResearchGraphState) -> dict[str, Any]:
        merged_tasks = _merge_completed_tasks(
            state.get("todo_items") or [],
            state.get("completed_task_results") or [],
        )
        state_for_report = cast(ResearchGraphState, {**state, "todo_items": merged_tasks})
        summary_state = self._to_summary_state(state_for_report)
        report = self.reporting.generate_report(summary_state)
        tool_events, task_dicts = self._drain_tool_events(summary_state, step=len(merged_tasks) + 1)
        return {
            "todo_items": task_dicts,
            "report_markdown": report,
            "events": self._emit_many(tool_events),
        }

    def _persist_report(self, state: ResearchGraphState) -> dict[str, Any]:
        report = state.get("report_markdown") or ""
        updates: dict[str, Any] = {}
        events: list[dict[str, Any]] = []

        note_event = self._persist_final_report(state, report)
        if note_event:
            updates["report_note_id"] = note_event.get("note_id")
            updates["report_note_path"] = note_event.get("note_path")
            events.append(self._emit(note_event))

        final_event = self._emit(
            {
                "type": "final_report",
                "report": report,
                "note_id": updates.get("report_note_id") or state.get("report_note_id"),
                "note_path": updates.get("report_note_path") or state.get("report_note_path"),
            }
        )
        done_event = self._emit({"type": "done"})
        events.extend([final_event, done_event])
        updates["events"] = events
        return updates

    def _unsupported_end(self, state: ResearchGraphState) -> dict[str, Any]:
        reason = state.get("unsupported_reason") or "不支持的输入"
        event = self._emit({"type": "error", "detail": reason})
        return {"events": [event]}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _stream_summary(
        self,
        summary_state: SummaryState,
        task: TodoItem,
        context: str,
        state: ResearchGraphState,
    ) -> str:
        summary_stream, summary_getter = self.summarizer.stream_task_summary(summary_state, task, context)
        for event in self._drain_tool_events(summary_state, step=self._current_step(state))[0]:
            self._emit(event)
        for chunk in summary_stream:
            if chunk:
                self._emit(
                    {
                        "type": "task_summary_chunk",
                        "task_id": task.id,
                        "content": chunk,
                        "note_id": task.note_id,
                        "step": self._current_step(state),
                        "stream_token": task.stream_token,
                    }
                )
            for event in self._drain_tool_events(summary_state, step=self._current_step(state))[0]:
                self._emit(event)
        return summary_getter()

    def _stream_summary_without_drain(
        self,
        summary_state: SummaryState,
        task: TodoItem,
        context: str,
        step: int,
    ) -> str:
        summary_stream, summary_getter = self.summarizer.stream_task_summary(summary_state, task, context)
        for chunk in summary_stream:
            if chunk:
                self._emit(
                    {
                        "type": "task_summary_chunk",
                        "task_id": task.id,
                        "content": chunk,
                        "note_id": task.note_id,
                        "step": step,
                        "stream_token": task.stream_token,
                    }
                )
        return summary_getter()

    def _run_node(
        self,
        node_name: str,
        state: ResearchGraphState,
        func: Callable[[ResearchGraphState], dict[str, Any]],
    ) -> dict[str, Any]:
        start = time.perf_counter()
        retry_count = _max_retry_count(state)
        try:
            result = func(state)
            self._log_node(
                state=state,
                node_name=node_name,
                status="success",
                duration=time.perf_counter() - start,
                retry_count=retry_count,
            )
            return result
        except Exception as exc:
            self._log_node(
                state=state,
                node_name=node_name,
                status="error",
                duration=time.perf_counter() - start,
                retry_count=retry_count,
                error_type=type(exc).__name__,
            )
            raise

    def _log_node(
        self,
        *,
        state: ResearchGraphState,
        node_name: str,
        status: str,
        duration: float,
        retry_count: int,
        error_type: str | None = None,
    ) -> None:
        logger.info(
            "research_graph_node",
            extra={
                "thread_id": state.get("thread_id"),
                "node_name": node_name,
                "execution_status": status,
                "duration": round(duration, 4),
                "retry_count": retry_count,
                "error_type": error_type,
            },
        )

    def _emit(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = {key: value for key, value in event.items() if value is not None}
        try:
            get_stream_writer()(payload)
        except RuntimeError:
            pass
        return payload

    def _emit_many(self, events: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        return [self._emit(event) for event in events]

    def _drain_tool_events_for_dict_tasks(self, tasks: list[dict[str, Any]], *, step: int | None) -> list[dict[str, Any]]:
        summary_state = SummaryState(
            research_topic="",
            todo_items=[_dict_to_task(item) for item in tasks],
        )
        events, _ = self._drain_tool_events(summary_state, step=step)
        return self._emit_many(events)

    def _drain_tool_events(self, summary_state: SummaryState, *, step: int | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        events = self.tool_tracker.drain(summary_state, step=step)
        return events, [_task_to_dict(task) for task in summary_state.todo_items]

    def _tool_events_since(self, event_id: int, *, task_id: int, step: int) -> list[dict[str, Any]]:
        payloads: list[dict[str, Any]] = []
        for event in self.tool_tracker.as_dicts():
            if int(event.get("id") or 0) <= event_id:
                continue
            if event.get("task_id") != task_id:
                continue
            payload: dict[str, Any] = {
                "type": "tool_call",
                "event_id": event.get("id"),
                "agent": event.get("agent"),
                "tool": event.get("tool"),
                "parameters": event.get("parsed_parameters") or {},
                "result": event.get("result") or "",
                "task_id": event.get("task_id"),
                "note_id": event.get("note_id"),
                "step": step,
            }
            notes_workspace = getattr(self.tool_tracker, "_notes_workspace", None) or self.config.notes_workspace
            if event.get("note_id") and notes_workspace:
                payload["note_path"] = str(Path(notes_workspace) / f"{event['note_id']}.md")
            payloads.append(payload)
        return payloads

    def _to_summary_state(self, state: ResearchGraphState) -> SummaryState:
        summary_state = SummaryState(research_topic=state.get("research_topic") or "")
        summary_state.todo_items = [_dict_to_task(item) for item in state.get("todo_items") or []]
        summary_state.web_research_results = list(state.get("web_research_results") or [])
        summary_state.sources_gathered = list(state.get("sources_gathered") or [])
        summary_state.research_loop_count = int(state.get("research_loop_count") or 0)
        summary_state.running_summary = state.get("report_markdown")
        summary_state.structured_report = state.get("report_markdown")
        summary_state.report_note_id = state.get("report_note_id")
        summary_state.report_note_path = state.get("report_note_path")
        return summary_state

    def _current_task(self, state: ResearchGraphState) -> dict[str, Any] | None:
        tasks = state.get("todo_items") or []
        index = int(state.get("current_task_index") or 0)
        if index < 0 or index >= len(tasks):
            return None
        return dict(tasks[index])

    def _replace_current_task(self, state: ResearchGraphState, task: dict[str, Any]) -> list[dict[str, Any]]:
        tasks = [dict(item) for item in state.get("todo_items") or []]
        index = int(state.get("current_task_index") or 0)
        if 0 <= index < len(tasks):
            tasks[index] = task
        return tasks

    def _current_step(self, state: ResearchGraphState) -> int:
        index = int(state.get("current_task_index") or 0)
        return index + 1

    def _persist_final_report(self, state: ResearchGraphState, report: str) -> dict[str, Any] | None:
        if not self.note_tool or not report.strip():
            return None

        note_title = f"研究报告：{state.get('research_topic')}".strip() or "研究报告"
        tags = ["deep_research", "report"]
        content = report.strip()

        note_id = self._find_existing_report_note_id(state)
        response = ""
        if note_id:
            response = self.note_tool.run(
                {
                    "action": "update",
                    "note_id": note_id,
                    "title": note_title,
                    "note_type": "conclusion",
                    "tags": tags,
                    "content": content,
                }
            )
            if response.startswith("❌"):
                note_id = None

        if not note_id:
            response = self.note_tool.run(
                {
                    "action": "create",
                    "title": note_title,
                    "note_type": "conclusion",
                    "tags": tags,
                    "content": content,
                }
            )
            note_id = _extract_note_id_from_text(response)

        if not note_id:
            return None

        payload: dict[str, Any] = {
            "type": "report_note",
            "note_id": note_id,
            "title": note_title,
            "content": content,
        }
        if self.config.notes_workspace:
            payload["note_path"] = str(Path(self.config.notes_workspace) / f"{note_id}.md")
        return payload

    def _find_existing_report_note_id(self, state: ResearchGraphState) -> str | None:
        if state.get("report_note_id"):
            return state["report_note_id"]

        for event in reversed(self.tool_tracker.as_dicts()):
            if event.get("tool") != "note":
                continue
            parameters = event.get("parsed_parameters") or {}
            if not isinstance(parameters, dict):
                continue
            action = parameters.get("action")
            if action not in {"create", "update"}:
                continue
            note_type = parameters.get("note_type")
            title = parameters.get("title")
            if note_type != "conclusion" and not (isinstance(title, str) and title.startswith("研究报告")):
                continue
            note_id = parameters.get("note_id") or self.tool_tracker._extract_note_id(event.get("result", ""))  # type: ignore[attr-defined]
            if note_id:
                return str(note_id)
        return None


def _task_to_dict(task: TodoItem) -> dict[str, Any]:
    return {
        "id": task.id,
        "title": task.title,
        "intent": task.intent,
        "query": task.query,
        "status": task.status,
        "summary": task.summary,
        "sources_summary": task.sources_summary,
        "notices": list(task.notices or []),
        "note_id": task.note_id,
        "note_path": task.note_path,
        "stream_token": task.stream_token,
    }


def _dict_to_task(payload: dict[str, Any]) -> TodoItem:
    return TodoItem(
        id=int(payload.get("id") or 0),
        title=str(payload.get("title") or "任务"),
        intent=str(payload.get("intent") or "聚焦主题的关键问题"),
        query=str(payload.get("query") or ""),
        status=str(payload.get("status") or "pending"),
        summary=payload.get("summary"),
        sources_summary=payload.get("sources_summary"),
        notices=list(payload.get("notices") or []),
        note_id=payload.get("note_id"),
        note_path=payload.get("note_path"),
        stream_token=payload.get("stream_token"),
    )


def _normalize_task(payload: dict[str, Any], fallback_id: int) -> dict[str, Any]:
    task = _task_to_dict(_dict_to_task({**payload, "id": payload.get("id") or fallback_id}))
    if not task["query"]:
        task["query"] = task["title"]
    return task


def _merge_completed_tasks(
    original_tasks: list[dict[str, Any]],
    completed_tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged = [_normalize_task(dict(task), index + 1) for index, task in enumerate(original_tasks)]
    by_id = {int(task.get("id") or 0): index for index, task in enumerate(merged)}
    for completed in completed_tasks:
        task = _normalize_task(dict(completed), int(completed.get("id") or 0))
        task_id = int(task.get("id") or 0)
        if task_id in by_id:
            merged[by_id[task_id]] = task
        else:
            by_id[task_id] = len(merged)
            merged.append(task)
    return sorted(merged, key=lambda item: int(item.get("id") or 0))


def _latest_tool_event_id(tool_tracker: ToolCallTracker) -> int:
    events = tool_tracker.as_dicts()
    return max([int(event.get("id") or 0) for event in events] or [0])


def _apply_note_metadata_from_tool_events(task: dict[str, Any], events: list[dict[str, Any]]) -> None:
    for event in events:
        note_id = event.get("note_id")
        note_path = event.get("note_path")
        if note_id:
            task["note_id"] = note_id
        if note_path:
            task["note_path"] = note_path


def _increment_retry(state: ResearchGraphState, phase: str) -> dict[str, int]:
    retry_counts = dict(state.get("retry_counts") or {})
    key = _retry_key(state, phase)
    retry_counts[key] = int(retry_counts.get(key, 0)) + 1
    return retry_counts


def _retry_key(state: ResearchGraphState, phase: str) -> str:
    return f"{phase}:{state.get('current_task_id')}"


def _max_retry_count(state: ResearchGraphState) -> int:
    retry_counts = state.get("retry_counts") or {}
    return max([int(value) for value in retry_counts.values()] or [0])


def _error_payload(phase: str, message: str, exc: BaseException | None = None) -> dict[str, Any]:
    return {
        "phase": phase,
        "message": message,
        "error_type": type(exc).__name__ if exc else None,
    }


def _extract_note_id_from_text(response: str) -> str | None:
    if not response:
        return None
    match = re.search(r"ID:\s*([^\n]+)", response)
    if not match:
        return None
    return match.group(1).strip()
