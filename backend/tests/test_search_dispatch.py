from __future__ import annotations

import logging

import pytest

import services.search as search_service
from config import Configuration


def test_duckduckgo_no_results_logs_warning_without_stacktrace(monkeypatch, caplog):
    def failing_run(_payload):
        raise RuntimeError("DuckDuckGo 搜索失败: No results found.")

    monkeypatch.setattr(search_service._GLOBAL_SEARCH_TOOL, "run", failing_run)
    config = Configuration(search_api="duckduckgo")

    with caplog.at_level(logging.WARNING, logger="services.search"):
        with pytest.raises(RuntimeError, match="No results found"):
            search_service.dispatch_search("unlikely query", config, 0)

    assert "returned no results" in caplog.text
    assert "Traceback" not in caplog.text
