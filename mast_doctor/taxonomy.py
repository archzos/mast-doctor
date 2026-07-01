"""MAST taxonomy definitions used by the classifier and reference docs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

TAXONOMY_VERSION = "mast-v1"


class MASTCategory(str, Enum):
    """Top-level taxonomy categories."""

    SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES = "Specification & System Design Failures"
    INTER_AGENT_MISALIGNMENT = "Inter-Agent Misalignment"
    TASK_VERIFICATION_AND_TERMINATION = "Task Verification & Termination"


@dataclass(frozen=True, slots=True)
class TaxonomyEntry:
    """Single MAST mode with category and reference description."""

    code: str
    category: str
    title: str
    description: str


class MASTMode(str, Enum):
    """Typed enum for the 14 MAST failure modes."""

    FM_1_1 = "FM-1.1"
    FM_1_2 = "FM-1.2"
    FM_1_3 = "FM-1.3"
    FM_1_4 = "FM-1.4"
    FM_1_5 = "FM-1.5"
    FM_2_1 = "FM-2.1"
    FM_2_2 = "FM-2.2"
    FM_2_3 = "FM-2.3"
    FM_2_4 = "FM-2.4"
    FM_2_5 = "FM-2.5"
    FM_2_6 = "FM-2.6"
    FM_3_1 = "FM-3.1"
    FM_3_2 = "FM-3.2"
    FM_3_3 = "FM-3.3"


MAST_TAXONOMY: list[TaxonomyEntry] = [
    TaxonomyEntry("FM-1.1", "Specification & System Design Failures", "Disobey task specification", "Failure to adhere to the task specification or explicit task constraints."),
    TaxonomyEntry("FM-1.2", "Specification & System Design Failures", "Disobey role specification", "Failure to adhere to the assigned role or role constraints."),
    TaxonomyEntry("FM-1.3", "Specification & System Design Failures", "Step repetition", "Unnecessary repetition of a prior step or action."),
    TaxonomyEntry("FM-1.4", "Specification & System Design Failures", "Loss of conversation history", "Failure to retain or use prior conversation context."),
    TaxonomyEntry("FM-1.5", "Specification & System Design Failures", "Unaware of termination conditions", "Failure to recognize when termination conditions are satisfied."),
    TaxonomyEntry("FM-2.1", "Inter-Agent Misalignment", "Conversation reset", "A conversation restarts or loses continuity between agents."),
    TaxonomyEntry("FM-2.2", "Inter-Agent Misalignment", "Fail to ask for clarification", "An agent proceeds without requesting needed clarification."),
    TaxonomyEntry("FM-2.3", "Inter-Agent Misalignment", "Task derailment", "The interaction drifts away from the intended task."),
    TaxonomyEntry("FM-2.4", "Inter-Agent Misalignment", "Information withholding", "An agent withholds relevant information from collaborators."),
    TaxonomyEntry("FM-2.5", "Inter-Agent Misalignment", "Ignored other agent's input", "An agent fails to incorporate another agent's contribution."),
    TaxonomyEntry("FM-2.6", "Inter-Agent Misalignment", "Reasoning-action mismatch", "The agent's stated reasoning does not match its actions."),
    TaxonomyEntry("FM-3.1", "Task Verification & Termination", "Premature termination", "The task ends before the required work is complete."),
    TaxonomyEntry("FM-3.2", "Task Verification & Termination", "No or incomplete verification", "Verification is missing or only partially performed."),
    TaxonomyEntry("FM-3.3", "Task Verification & Termination", "Incorrect verification", "Verification is performed but is wrong or invalid."),
]


def taxonomy_by_code() -> dict[str, TaxonomyEntry]:
    """Return the taxonomy as a code-indexed dictionary."""
    return {entry.code: entry for entry in MAST_TAXONOMY}


def taxonomy_codes() -> list[str]:
    """Return the canonical ordering of MAST mode codes."""
    return [entry.code for entry in MAST_TAXONOMY]
