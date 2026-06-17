"""Regression tests for the LangGraph research runner."""

from __future__ import annotations

import time
from typing import Any

import graph.nodes as graph_nodes
from config import Configuration
from graph.runner import ResearchGraphRunner
from models import TodoItem
from services.tool_events import ToolCallTracker


class FakePlanner:
    def __init__(self, tasks: list[TodoItem] | None = None) -> None:
        self.tasks = tasks if tasks is not None else [TodoItem(id=1, title="背景", intent="了解背景", query="query")]

    def plan_todo_list(self, state):
        state.todo_items = list(self.tasks)
        return list(self.tasks)

    def create_fallback_task(self, state):
        return TodoItem(id=1, title="基础背景梳理", intent="收集核心背景", query="fallback query")


class FakeSummarizer:
    def __init__(self, tracker: ToolCallTracker | None = None, fail_times: int = 0) -> None:
        self.tracker = tracker
        self.fail_times = fail_times
        self.calls = 0

    def summarize_task(self, state, task, context):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("summary failed")
        if self.tracker:
            self.tracker.record(
                {
                    "agent_name": "任务总结专家",
                    "tool_name": "note",
                    "raw_parameters": "{}",
                    "parsed_parameters": {"task_id": task.id, "note_id": "note_test"},
                    "result": "ok",
                }
            )
        return "任务总结"

    def stream_task_summary(self, state, task, context):
        def generator():
            yield "任务"
            yield "总结"

        return generator(), lambda: "任务总结"


class FakeReporter:
    def generate_report(self, state):
        return "最终报告"


class FakeNoteTool:
    def run(self, parameters: dict[str, Any]) -> str:
        action = parameters.get("action")
        if action == "create":
            return "✅ 笔记创建成功\nID: note_report\n标题: report"
        if action == "update":
            return "✅ 笔记更新成功: note_report"
        return "ok"


def make_runner(
    *,
    planner: FakePlanner | None = None,
    summarizer: FakeSummarizer | None = None,
    tracker: ToolCallTracker | None = None,
    enable_checkpoint: bool = False,
    max_task_retries: int = 1,
    note_tool: Any | None = None,
) -> ResearchGraphRunner:
    actual_tracker = tracker or ToolCallTracker(notes_workspace=None)
    config = Configuration(
        enable_notes=False,
        enable_checkpoint=enable_checkpoint,
        max_task_retries=max_task_retries,
        llm_provider="ollama",
    )
    return ResearchGraphRunner(
        config=config,
        planner=planner or FakePlanner(),
        summarizer=summarizer or FakeSummarizer(),
        reporting=FakeReporter(),
        tool_tracker=actual_tracker,
        note_tool=note_tool,
    )


def successful_search(query, config, loop_count):
    return (
        {
            "results": [
                {
                    "title": "Source",
                    "url": "https://example.com",
                    "content": "content",
                    "raw_content": "raw",
                }
            ],
            "backend": "duckduckgo",
            "answer": None,
            "notices": [],
        },
        [],
        None,
        "duckduckgo",
    )


def empty_search(query, config, loop_count):
    return ({"results": [], "backend": "duckduckgo", "answer": None, "notices": []}, [], None, "duckduckgo")


def test_graph_compiles():
    runner = make_runner()
    assert runner.app is not None


def test_normal_path_returns_report_and_completed_task(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    result = make_runner().run("topic", thread_id="thread-normal")

    assert result.report_markdown == "最终报告"
    assert result.todo_items[0].status == "completed"
    assert result.todo_items[0].summary == "任务总结"


def test_tasks_run_in_parallel_after_planning(monkeypatch):
    tasks = [
        TodoItem(id=1, title="任务一", intent="了解 A", query="query a"),
        TodoItem(id=2, title="任务二", intent="了解 B", query="query b"),
    ]
    calls: list[str] = []

    def slow_search(query, config, loop_count):
        calls.append(query)
        time.sleep(0.2)
        return successful_search(query, config, loop_count)

    monkeypatch.setattr(graph_nodes, "dispatch_search", slow_search)
    start = time.perf_counter()
    result = make_runner(planner=FakePlanner(tasks=tasks)).run("topic", thread_id="thread-parallel")
    elapsed = time.perf_counter() - start

    assert sorted(calls) == ["query a", "query b"]
    assert [task.status for task in result.todo_items] == ["completed", "completed"]
    assert elapsed < 0.35


def test_stream_path_emits_compatible_events(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    events = list(make_runner().run_stream("topic", thread_id="thread-stream"))
    event_types = [event["type"] for event in events]

    assert event_types[0] == "status"
    assert "todo_list" in event_types
    assert "sources" in event_types
    assert "task_summary_chunk" in event_types
    assert event_types[-2:] == ["final_report", "done"]


def test_empty_search_skips_task(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", empty_search)
    result = make_runner().run("topic", thread_id="thread-empty")

    assert result.todo_items[0].status == "skipped"
    assert result.report_markdown == "最终报告"


def test_planner_fallback_when_no_tasks(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    result = make_runner(planner=FakePlanner(tasks=[])).run("topic", thread_id="thread-fallback")

    assert result.todo_items[0].title == "基础背景梳理"
    assert result.todo_items[0].status == "completed"


def test_tool_call_updates_task_note_metadata(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    tracker = ToolCallTracker(notes_workspace="/tmp/notes")
    summarizer = FakeSummarizer(tracker=tracker)
    result = make_runner(tracker=tracker, summarizer=summarizer).run("topic", thread_id="thread-tool")

    assert result.todo_items[0].note_id == "note_test"
    assert result.todo_items[0].note_path == "/tmp/notes/note_test.md"


def test_search_exception_retries_until_limit(monkeypatch):
    calls = {"count": 0}

    def failing_search(query, config, loop_count):
        calls["count"] += 1
        raise RuntimeError("search failed")

    monkeypatch.setattr(graph_nodes, "dispatch_search", failing_search)
    result = make_runner(max_task_retries=1).run("topic", thread_id="thread-search-error")

    assert calls["count"] == 2
    assert result.todo_items[0].status == "failed"


def test_summary_exception_retries_until_limit(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    summarizer = FakeSummarizer(fail_times=2)
    result = make_runner(summarizer=summarizer, max_task_retries=1).run("topic", thread_id="thread-summary-error")

    assert summarizer.calls == 2
    assert result.todo_items[0].status == "failed"


def test_checkpoint_uses_thread_id(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    runner = make_runner(enable_checkpoint=True)
    result = runner.run("topic", thread_id="thread-checkpoint")

    assert result.report_markdown == "最终报告"
    assert runner.checkpointer is not None


def test_persist_report_side_effect_can_be_mocked(monkeypatch):
    monkeypatch.setattr(graph_nodes, "dispatch_search", successful_search)
    runner = make_runner(note_tool=FakeNoteTool())
    events = list(runner.run_stream("topic", thread_id="thread-note"))

    report_note = next(event for event in events if event["type"] == "report_note")
    assert report_note["note_id"] == "note_report"
