"""Serializable state schema for the LangGraph research workflow."""

from __future__ import annotations

import operator
from typing import Any

from typing_extensions import Annotated, TypedDict


class ResearchGraphState(TypedDict, total=False):
    """State shared by LangGraph nodes.

    Keep this structure serializable. Runtime dependencies such as LLM clients,
    tools, locks, queues, and service objects live on the runner/nodes object.
    """

    thread_id: str
    research_topic: str
    search_api: str | None
    max_task_retries: int
    streaming: bool

    todo_items: list[dict[str, Any]]
    task_payload: dict[str, Any] | None
    completed_task_results: Annotated[list[dict[str, Any]], operator.add]
    current_task_index: int
    current_task_id: int | None
    current_step: int | None

    current_context: str | None
    current_sources_summary: str | None
    current_backend: str | None
    current_error: dict[str, Any] | None
    current_summary: str | None
    current_search_has_results: bool

    web_research_results: Annotated[list[str], operator.add]
    sources_gathered: Annotated[list[str], operator.add]
    research_loop_count: int

    report_markdown: str | None
    report_note_id: str | None
    report_note_path: str | None

    events: Annotated[list[dict[str, Any]], operator.add]
    errors: Annotated[list[dict[str, Any]], operator.add]
    retry_counts: dict[str, int]

    unsupported_reason: str | None


def initial_research_state(
    *,
    topic: str,
    search_api: str | None = None,
    thread_id: str,
    max_task_retries: int,
    streaming: bool,
) -> ResearchGraphState:
    """Create the initial serializable state for a research run."""
    return {
        "thread_id": thread_id,
        "research_topic": topic,
        "search_api": search_api,
        "max_task_retries": max_task_retries,
        "streaming": streaming,
        "todo_items": [],
        "task_payload": None,
        "completed_task_results": [],
        "current_task_index": 0,
        "current_task_id": None,
        "current_step": None,
        "current_context": None,
        "current_sources_summary": None,
        "current_backend": None,
        "current_error": None,
        "current_summary": None,
        "current_search_has_results": False,
        "web_research_results": [],
        "sources_gathered": [],
        "research_loop_count": 0,
        "report_markdown": None,
        "report_note_id": None,
        "report_note_path": None,
        "events": [],
        "errors": [],
        "retry_counts": {},
        "unsupported_reason": None,
    }
