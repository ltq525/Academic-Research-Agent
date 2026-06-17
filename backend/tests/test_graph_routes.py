"""Unit tests for LangGraph routing functions."""

from graph.routes import (
    route_after_plan,
    route_after_search,
    route_after_summary,
    route_after_validate,
    route_has_next_task,
    route_parallel_tasks,
)


def test_route_after_validate_rejects_unsupported_input():
    assert route_after_validate({"unsupported_reason": "empty"}) == "unsupported_end"
    assert route_after_validate({"unsupported_reason": None}) == "plan_tasks"


def test_route_after_plan_uses_fallback_when_no_tasks():
    assert route_after_plan({"todo_items": []}) == "create_fallback_task"
    assert route_after_plan({"todo_items": [{"id": 1}]}) == "prepare_tasks"


def test_route_has_next_task_loops_until_all_tasks_done():
    assert route_has_next_task({"current_task_index": 0, "todo_items": [{"id": 1}]}) == "mark_task_in_progress"
    assert route_has_next_task({"current_task_index": 1, "todo_items": [{"id": 1}]}) == "generate_report"


def test_route_parallel_tasks_fans_out_all_tasks():
    routes = route_parallel_tasks(
        {
            "thread_id": "thread",
            "research_topic": "topic",
            "todo_items": [{"id": 1, "title": "A"}, {"id": 2, "title": "B"}],
        }
    )

    assert len(routes) == 2
    assert [route.node for route in routes] == ["run_task", "run_task"]
    assert [route.arg["current_task_id"] for route in routes] == [1, 2]
    assert route_parallel_tasks({"todo_items": []}) == "generate_report"


def test_route_after_search_handles_results_empty_and_retry_limit():
    assert route_after_search({"current_search_has_results": True}) == "prepare_context"
    assert route_after_search({"current_search_has_results": False}) == "mark_task_skipped"
    assert (
        route_after_search(
            {
                "current_task_id": 1,
                "current_error": {"message": "boom"},
                "retry_counts": {"search:1": 1},
                "max_task_retries": 2,
            }
        )
        == "retry_search"
    )
    assert (
        route_after_search(
            {
                "current_task_id": 1,
                "current_error": {"message": "boom"},
                "retry_counts": {"search:1": 3},
                "max_task_retries": 2,
            }
        )
        == "mark_task_failed"
    )


def test_route_after_summary_handles_retry_limit():
    assert route_after_summary({"current_error": None}) == "mark_task_completed"
    assert (
        route_after_summary(
            {
                "current_task_id": 1,
                "current_error": {"message": "boom"},
                "retry_counts": {"summary:1": 1},
                "max_task_retries": 1,
            }
        )
        == "retry_summary"
    )
    assert (
        route_after_summary(
            {
                "current_task_id": 1,
                "current_error": {"message": "boom"},
                "retry_counts": {"summary:1": 2},
                "max_task_retries": 1,
            }
        )
        == "mark_task_failed"
    )
