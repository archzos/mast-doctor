"""Tests for DuckDB persistence of MAST run reports."""

from __future__ import annotations

from pathlib import Path

from mast_doctor.classifier import MockJudgeClient, _classify_segments
from mast_doctor.models import FailureLabel, RunReport, TraceSegment
from mast_doctor.report.store import fetch_dashboard_payload, fetch_latest_run, write_run_report


def test_write_and_fetch_run_report(tmp_path: Path) -> None:
    report = RunReport(
        run_id="run-1",
        framework="autogen",
        trace_id="trace-1",
        labels=[
            FailureLabel(
                detected=True,
                mode="FM-1.3",
                category="Specification & System Design Failures",
                confidence=0.9,
                evidence_excerpt="step repetition",
                reasoning="matched",
                segment_index=1,
            )
        ],
        segments=[TraceSegment(agent_id="a", action_type="message", content="hello")],
        metadata={"source_file": "fixture.json"},
    )
    db_path = tmp_path / "results.duckdb"
    write_run_report(db_path=str(db_path), report=report)

    latest = fetch_latest_run(str(db_path))
    assert latest is not None
    assert latest["run_id"] == "run-1"
    assert latest["labels"][0]["mode"] == "FM-1.3"

    payload = fetch_dashboard_payload(str(db_path))
    assert "run_rollups" in payload
    assert "run_trends" in payload
