"""CrewAI adapter that loads and normalizes crew/task execution traces."""

from __future__ import annotations

import json
from pathlib import Path

from mast_doctor.trace_parser import parse_trace


class CrewAIAdapter:
    """Load CrewAI traces from JSON fixtures and normalize them."""

    framework = "crewai"

    def load_trace(self, path: str) -> list:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return parse_trace(payload)
