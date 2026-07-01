"""Adapters that normalize framework-specific trace payloads."""

from mast_doctor.adapters.autogen_adapter import AutoGenAdapter
from mast_doctor.adapters.crewai_adapter import CrewAIAdapter
from mast_doctor.adapters.langgraph_adapter import LangGraphAdapter

__all__ = ["AutoGenAdapter", "CrewAIAdapter", "LangGraphAdapter"]
