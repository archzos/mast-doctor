"""Golden-trace tests for evidence-backed MAST labeling."""

from __future__ import annotations

import json
from pathlib import Path

from mast_doctor.adapters.autogen_adapter import AutoGenAdapter
from mast_doctor.classifier import MockJudgeClient, _classify_segments, classify_trace_file
from mast_doctor.models import TraceSegment


class _MockAdapter:
    def __init__(self, trace_file: str) -> None:
        self.trace_file = trace_file

    def load_trace(self, path: str):
        return AutoGenAdapter().load_trace(path)


def test_golden_trace_step_repetition_detected(monkeypatch, tmp_path: Path) -> None:
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"judge": {"provider": "mock"}, "storage": {"output_db": str(tmp_path / "results.duckdb")}, "parsing": {"segment_window": 3}}), encoding="utf-8")

    monkeypatch.setattr("mast_doctor.classifier._default_judge", lambda _cfg: MockJudgeClient())
    report = classify_trace_file(
        framework="autogen",
        trace_file=str(Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "autogen_run_1.json"),
        config_path=str(config),
        adapter=_MockAdapter("x"),
        dry_run=False,
    )

    assert report is not None
    assert any(label.mode == "FM-1.3" for label in report.labels if label.detected)


def test_golden_trace_ignored_input_detected() -> None:
    segments = [
        TraceSegment(agent_id="a", action_type="message", content="Please incorporate the other agent's recommendation."),
        TraceSegment(agent_id="b", action_type="message", content="I will ignore that and continue."),
    ]
    labels = _classify_segments(segments=segments, judge=MockJudgeClient(), window=2)
    assert any(label.mode == "FM-2.5" for label in labels if label.detected)


def test_golden_trace_clarification_failure_detected() -> None:
    segments = [
        TraceSegment(agent_id="a", action_type="message", content="We need the missing parameter before continuing."),
        TraceSegment(agent_id="b", action_type="message", content="Proceeding without asking."),
    ]
    labels = _classify_segments(segments=segments, judge=MockJudgeClient(), window=2)
    assert any(label.mode == "FM-2.2" for label in labels if label.detected)


def test_golden_trace_verification_failure_detected() -> None:
    segments = [
        TraceSegment(agent_id="a", action_type="message", content="Please verify the result against the source."),
        TraceSegment(agent_id="b", action_type="message", content="Verified output without checking the source."),
    ]
    labels = _classify_segments(segments=segments, judge=MockJudgeClient(), window=2)
    assert any(label.mode == "FM-3.2" for label in labels if label.detected)


def test_multi_label_output_supported(monkeypatch, tmp_path: Path) -> None:
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"judge": {"provider": "mock"}, "storage": {"output_db": str(tmp_path / "results.duckdb")}, "parsing": {"segment_window": 2}}), encoding="utf-8")

    monkeypatch.setattr("mast_doctor.classifier._default_judge", lambda _cfg: MockJudgeClient())
    report = classify_trace_file(
        framework="autogen",
        trace_file=str(Path(__file__).resolve().parents[1] / "examples" / "sample_traces" / "autogen_run_1.json"),
        config_path=str(config),
        adapter=_MockAdapter("x"),
        dry_run=False,
    )

    assert report is not None
    detected_modes = {label.mode for label in report.labels if label.detected}
    assert "FM-1.3" in detected_modes
    assert len(detected_modes) >= 1
