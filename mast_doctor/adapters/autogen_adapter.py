"""AutoGen adapter that loads and normalizes conversation-style trace logs."""

from __future__ import annotations

import json
from pathlib import Path

from mast_doctor.trace_parser import parse_trace


class AutoGenAdapter:
    """Load AutoGen traces from JSON fixtures and normalize them."""

    framework = "autogen"

    def load_trace(self, path: str) -> list:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return parse_trace(payload)
