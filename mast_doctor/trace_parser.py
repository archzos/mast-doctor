"""Framework-agnostic trace normalization for AutoGen, CrewAI, and LangGraph."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from mast_doctor.models import TraceSegment


def _parse_items(items: Sequence[Mapping[str, object]]) -> list[TraceSegment]:
    segments: list[TraceSegment] = []
    for item in items:
        segments.append(
            TraceSegment(
                agent_id=str(item.get("agent_id", "unknown")),
                action_type=str(item.get("action_type", "message")),
                content=str(item.get("content", "")),
                timestamp=item.get("timestamp"),
                metadata={
                    k: v
                    for k, v in item.items()
                    if k not in {"agent_id", "action_type", "content", "timestamp"}
                },
            )
        )
    return segments


def parse_trace(payload: Mapping[str, object]) -> list[TraceSegment]:
    """Normalize framework-specific traces into ordered TraceSegment objects."""
    for key in ("messages", "steps", "nodes", "events"):
        value = payload.get(key)
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            items = [item for item in value if isinstance(item, Mapping)]
            if items:
                return _parse_items(items)
    raise ValueError("Unsupported trace payload shape")
