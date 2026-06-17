"""Named routing functions for the LangGraph research workflow."""

from __future__ import annotations

from typing import Literal

from langgraph.types import Send

from .state import ResearchGraphState


def route_after_validate(state: ResearchGraphState) -> Literal["plan_tasks", "unsupported_end"]:
    """Route invalid input to a terminal unsupported node."""
    if state.get("unsupported_reason"):
        return "unsupported_end"
    return "plan_tasks"


def route_after_plan(state: ResearchGraphState) -> Literal["create_fallback_task", "prepare_tasks"]:
    """Route empty planner output to the fallback task node."""
    if state.get("todo_items"):
        return "prepare_tasks"
    return "create_fallback_task"


def route_has_next_task(state: ResearchGraphState) -> Literal["mark_task_in_progress", "generate_report"]:
    """Continue task loop while pending tasks remain."""
    current_index = int(state.get("current_task_index") or 0)
    tasks = state.get("todo_items") or []
    if current_index < len(tasks):
        return "mark_task_in_progress"
    return "generate_report"


def route_parallel_tasks(state: ResearchGraphState) -> list[Send] | Literal["generate_report"]:
    """Fan out prepared tasks so LangGraph can execute sub-agents in parallel."""
    tasks = state.get("todo_items") or []
    if not tasks:
        return "generate_report"

    shared_state = {
        "thread_id": state.get("thread_id"),
        "research_topic": state.get("research_topic"),
        "search_api": state.get("search_api"),
        "max_task_retries": state.get("max_task_retries"),
        "streaming": state.get("streaming"),
    }
    sends: list[Send] = []
    for index, task in enumerate(tasks):
        sends.append(
            Send(
                "run_task",
                {
                    **shared_state,
                    "todo_items": tasks,
                    "task_payload": task,
                    "current_task_index": index,
                    "current_task_id": task.get("id"),
                    "current_step": index + 1,
                    "research_loop_count": index,
                    "retry_counts": {},
                    "events": [],
                    "errors": [],
                },
            )
        )
    return sends


def route_after_search(
    state: ResearchGraphState,
) -> Literal["prepare_context", "retry_search", "mark_task_skipped", "mark_task_failed"]:
    """Route search result, retryable search error, or empty sources."""
    if state.get("current_error"):
        retry_key = _retry_key(state, "search")
        if _retry_count(state, retry_key) <= int(state.get("max_task_retries") or 0):
            return "retry_search"
        return "mark_task_failed"

    if state.get("current_search_has_results"):
        return "prepare_context"
    return "mark_task_skipped"


def route_after_summary(
    state: ResearchGraphState,
) -> Literal["mark_task_completed", "retry_summary", "mark_task_failed"]:
    """Route completed summary or retryable summarization error."""
    if state.get("current_error"):
        retry_key = _retry_key(state, "summary")
        if _retry_count(state, retry_key) <= int(state.get("max_task_retries") or 0):
            return "retry_summary"
        return "mark_task_failed"
    return "mark_task_completed"


def _retry_key(state: ResearchGraphState, phase: str) -> str:
    task_id = state.get("current_task_id")
    return f"{phase}:{task_id}"


def _retry_count(state: ResearchGraphState, key: str) -> int:
    retry_counts = state.get("retry_counts") or {}
    return int(retry_counts.get(key, 0))
