"""Tests for framework trace normalization."""

from __future__ import annotations

import json
from pathlib import Path

from mast_doctor.adapters.autogen_adapter import AutoGenAdapter
from mast_doctor.adapters.crewai_adapter import CrewAIAdapter
from mast_doctor.adapters.langgraph_adapter import LangGraphAdapter
from mast_doctor.trace_parser import parse_trace


def test_parse_autogen_trace(tmp_path: Path) -> None:
    payload = json.loads((Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "autogen_run_1.json").read_text(encoding="utf-8"))
    segments = parse_trace(payload)
    assert len(segments) == 3
    assert segments[0].agent_id == "agent-a"


def test_autogen_adapter_loads_fixture() -> None:
    adapter = AutoGenAdapter()
    segments = adapter.load_trace(str(Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "autogen_run_1.json"))
    assert len(segments) == 3
    assert segments[-1].content == "Final answer: done."


def test_crewai_and_langgraph_adapters_normalize() -> None:
    crew = CrewAIAdapter().load_trace(str(Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "crewai_run_1.json"))
    lang = LangGraphAdapter().load_trace(str(Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "langgraph_run_1.json"))
    assert crew[0].agent_id == "planner"
    assert lang[1].action_type == "state"
