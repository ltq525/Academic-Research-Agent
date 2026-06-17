"""LangGraph runner preserving the existing DeepResearchAgent public API."""

from __future__ import annotations

from typing import Any, Iterator, cast
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from config import Configuration
from models import SummaryStateOutput
from services.planner import PlanningService
from services.reporter import ReportingService
from services.summarizer import SummarizationService
from services.tool_events import ToolCallTracker

from .nodes import ResearchGraphNodes, _dict_to_task
from .routes import (
    route_after_plan,
    route_after_validate,
    route_parallel_tasks,
)
from .state import ResearchGraphState, initial_research_state


class ResearchGraphRunner:
    """Build and execute the LangGraph research workflow."""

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
        """Initialize the runner with workflow dependencies."""
        self.config = config
        self.nodes = ResearchGraphNodes(
            config=config,
            planner=planner,
            summarizer=summarizer,
            reporting=reporting,
            tool_tracker=tool_tracker,
            note_tool=note_tool,
        )
        self.graph = self._build_graph()
        self.checkpointer = InMemorySaver() if getattr(config, "enable_checkpoint", False) else None
        self.app = self.graph.compile(checkpointer=self.checkpointer)

    def run(self, topic: str, *, thread_id: str | None = None) -> SummaryStateOutput:
        """Execute the workflow synchronously and return the final report."""
        actual_thread_id = thread_id or _new_thread_id()
        final_state = cast(
            ResearchGraphState,
            self.app.invoke(
                self._initial_state(topic=topic, thread_id=actual_thread_id, streaming=False),
                config=self._runtime_config(actual_thread_id),
            ),
        )
        return self._to_output(final_state)

    def run_stream(self, topic: str, *, thread_id: str | None = None) -> Iterator[dict[str, Any]]:
        """Execute the workflow and yield SSE-compatible events."""
        actual_thread_id = thread_id or _new_thread_id()
        initial_state = self._initial_state(topic=topic, thread_id=actual_thread_id, streaming=True)
        yield from self.app.stream(
            initial_state,
            config=self._runtime_config(actual_thread_id),
            stream_mode="custom",
        )

    def _build_graph(self) -> StateGraph:
        graph = StateGraph(ResearchGraphState)

        graph.add_node("validate_input", self.nodes.validate_input)
        graph.add_node("plan_tasks", self.nodes.plan_tasks)
        graph.add_node("create_fallback_task", self.nodes.create_fallback_task)
        graph.add_node("prepare_tasks", self.nodes.prepare_tasks)
        graph.add_node("run_task", self.nodes.run_task)
        graph.add_node("mark_task_in_progress", self.nodes.mark_task_in_progress)
        graph.add_node("search_task", self.nodes.search_task)
        graph.add_node("retry_search", self.nodes.retry_search)
        graph.add_node("prepare_context", self.nodes.prepare_context)
        graph.add_node("summarize_task", self.nodes.summarize_task)
        graph.add_node("retry_summary", self.nodes.retry_summary)
        graph.add_node("mark_task_completed", self.nodes.mark_task_completed)
        graph.add_node("mark_task_skipped", self.nodes.mark_task_skipped)
        graph.add_node("mark_task_failed", self.nodes.mark_task_failed)
        graph.add_node("generate_report", self.nodes.generate_report)
        graph.add_node("persist_report", self.nodes.persist_report)
        graph.add_node("unsupported_end", self.nodes.unsupported_end)

        graph.add_edge(START, "validate_input")
        graph.add_conditional_edges(
            "validate_input",
            route_after_validate,
            {
                "plan_tasks": "plan_tasks",
                "unsupported_end": "unsupported_end",
            },
        )
        graph.add_conditional_edges(
            "plan_tasks",
            route_after_plan,
            {
                "create_fallback_task": "create_fallback_task",
                "prepare_tasks": "prepare_tasks",
            },
        )
        graph.add_edge("create_fallback_task", "prepare_tasks")
        graph.add_conditional_edges(
            "prepare_tasks",
            route_parallel_tasks,
            ["run_task", "generate_report"],
        )
        graph.add_edge("run_task", "generate_report")

        # Legacy fine-grained nodes remain registered for compatibility and
        # targeted tests. The production task path above uses a branch-local
        # run_task node so LangGraph can fan out all planned sub-agent tasks.
        graph.add_edge("mark_task_in_progress", "search_task")
        graph.add_edge("search_task", "prepare_context")
        graph.add_edge("retry_search", "search_task")
        graph.add_edge("prepare_context", "summarize_task")
        graph.add_edge("summarize_task", "mark_task_completed")
        graph.add_edge("retry_summary", "summarize_task")
        graph.add_edge("mark_task_completed", "generate_report")
        graph.add_edge("mark_task_skipped", "generate_report")
        graph.add_edge("mark_task_failed", "generate_report")
        graph.add_edge("generate_report", "persist_report")
        graph.add_edge("persist_report", END)
        graph.add_edge("unsupported_end", END)
        return graph

    def _initial_state(self, *, topic: str, thread_id: str, streaming: bool) -> ResearchGraphState:
        search_api = self.config.search_api.value if hasattr(self.config.search_api, "value") else str(self.config.search_api)
        return initial_research_state(
            topic=topic,
            search_api=search_api,
            thread_id=thread_id,
            max_task_retries=int(getattr(self.config, "max_task_retries", 2)),
            streaming=streaming,
        )

    def _runtime_config(self, thread_id: str) -> RunnableConfig:
        return RunnableConfig(configurable={"thread_id": thread_id})

    def _to_output(self, state: ResearchGraphState) -> SummaryStateOutput:
        report = state.get("report_markdown") or ""
        return SummaryStateOutput(
            running_summary=report,
            report_markdown=report,
            todo_items=[_dict_to_task(item) for item in state.get("todo_items") or []],
        )


def _new_thread_id() -> str:
    return f"research-{uuid4().hex}"
