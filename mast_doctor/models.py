"""Core data models for MAST trace normalization, labeling, and reporting."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TraceSegment:
    """Normalized trace event used across all supported frameworks."""

    agent_id: str
    action_type: str
    content: str
    timestamp: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FailureLabel:
    """Evidence-backed label emitted by the MAST classifier."""

    detected: bool
    mode: str | None
    category: str | None
    confidence: float
    evidence_excerpt: str
    reasoning: str
    segment_index: int | None = None


@dataclass(slots=True)
class RunReport:
    """Persisted output for one classified trace run."""

    run_id: str
    framework: str
    trace_id: str
    labels: list[FailureLabel]
    segments: list[TraceSegment]
    metadata: dict[str, Any] = field(default_factory=dict)
