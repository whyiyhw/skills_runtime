"""Tests for RuntimeEventLogger."""
import pytest

from skills_runtime.models.execution import RuntimeEvent
from skills_runtime.runtime.event_logger import RuntimeEventLogger


def test_event_logger_collects_events():
    logger = RuntimeEventLogger(bridge_to_logging=False)
    logger.log("route", "info", "Routed", query="demo")
    logger.log("load", "info", "Loaded", skill_id="x")
    events = logger.events()
    assert len(events) == 2
    assert events[0].phase == "route"
    assert events[0].level == "info"
    assert events[0].message == "Routed"
    assert events[0].data["query"] == "demo"
    assert events[0].timestamp > 0


def test_event_logger_events_have_timestamp():
    logger = RuntimeEventLogger(bridge_to_logging=False)
    logger.log("execute", "info", "Done")
    events = logger.events()
    assert len(events) == 1
    assert events[0].timestamp > 0


def test_event_logger_phase_level_message():
    logger = RuntimeEventLogger(bridge_to_logging=False)
    logger.log("load", "error", "Failed", error="missing")
    events = logger.events()
    assert events[0].phase == "load"
    assert events[0].level == "error"
    assert events[0].message == "Failed"
    assert events[0].data["error"] == "missing"
