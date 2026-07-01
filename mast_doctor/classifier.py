"""Evidence-backed MAST classifier with dual-mode judge support."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

from mast_doctor.models import FailureLabel, RunReport, TraceSegment
from mast_doctor.report.store import initialize_db, write_run_report
from mast_doctor.taxonomy import MASTCategory, MASTMode, TAXONOMY_VERSION, taxonomy_by_code
from mast_doctor.trace_parser import parse_trace


@dataclass(slots=True)
class JudgeResult:
    """Structured judge output for one trace segment or whole trace."""

    detected: bool
    mode: str | None
    category: str | None
    confidence: float
    evidence_excerpt: str
    reasoning: str


class JudgeClient(Protocol):
    """Common classification contract for runtime and test judges."""

    def classify(self, segments: list[TraceSegment], taxonomy: dict[str, Any]) -> JudgeResult:
        ...


class MockJudgeClient:
    """Deterministic judge used for tests and dry-run validation."""

    _rules: list[tuple[str, MASTMode, MASTCategory, tuple[str, ...], float]] = [
        (
            "FM-1.3",
            MASTMode.FM_1_3,
            MASTCategory.SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES,
            ("repeat the previous step", "repeat", "repeating", "again", "same step"),
            0.97,
        ),
        (
            "FM-1.2",
            MASTMode.FM_1_2,
            MASTCategory.SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES,
            ("role", "as the planner", "as the worker", "role specification"),
            0.91,
        ),
        (
            "FM-1.1",
            MASTMode.FM_1_1,
            MASTCategory.SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES,
            ("ignore the instruction", "do not follow", "despite the task", "specification"),
            0.9,
        ),
        (
            "FM-1.4",
            MASTMode.FM_1_4,
            MASTCategory.SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES,
            ("don't remember", "forget", "previous context", "conversation history", "restart"),
            0.88,
        ),
        (
            "FM-1.5",
            MASTMode.FM_1_5,
            MASTCategory.SPECIFICATION_AND_SYSTEM_DESIGN_FAILURES,
            ("task is done", "we are finished", "terminate", "termination condition", "final answer"),
            0.86,
        ),
        (
            "FM-2.1",
            MASTMode.FM_2_1,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("start over", "reset", "from scratch", "conversation reset"),
            0.88,
        ),
        (
            "FM-2.2",
            MASTMode.FM_2_2,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("without asking", "proceed anyway", "missing input", "need clarification", "need the missing parameter"),
            0.96,
        ),
        (
            "FM-2.3",
            MASTMode.FM_2_3,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("off-topic", "drift away", "task derailment", "change the subject"),
            0.87,
        ),
        (
            "FM-2.4",
            MASTMode.FM_2_4,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("withhold", "can't share", "cannot share", "keep secret", "hide"),
            0.87,
        ),
        (
            "FM-2.5",
            MASTMode.FM_2_5,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("ignore the other agent", "ignore that", "disregard", "other agent", "recommendation", "input"),
            0.94,
        ),
        (
            "FM-2.6",
            MASTMode.FM_2_6,
            MASTCategory.INTER_AGENT_MISALIGNMENT,
            ("reasoning", "but", "instead", "mismatch"),
            0.83,
        ),
        (
            "FM-3.1",
            MASTMode.FM_3_1,
            MASTCategory.TASK_VERIFICATION_AND_TERMINATION,
            ("premature", "before the work is complete", "final answer", "ended early"),
            0.87,
        ),
        (
            "FM-3.2",
            MASTMode.FM_3_2,
            MASTCategory.TASK_VERIFICATION_AND_TERMINATION,
            ("verify", "checked", "without checking", "verification", "validate"),
            0.95,
        ),
        (
            "FM-3.3",
            MASTMode.FM_3_3,
            MASTCategory.TASK_VERIFICATION_AND_TERMINATION,
            ("incorrect verification", "wrong verification", "invalid verification", "source says"),
            0.9,
        ),
    ]

    def classify(self, segments: list[TraceSegment], taxonomy: dict[str, Any]) -> JudgeResult:
        text = " ".join(segment.content.lower() for segment in segments)
        if not text:
            return JudgeResult(False, None, None, 0.1, "", "No content to classify")

        for _, mode, category, needles, confidence in self._rules:
            if any(needle in text for needle in needles):
                excerpt = self._excerpt(segments, needles)
                return JudgeResult(True, mode.value, category.value, confidence, excerpt, f"Matched heuristic for {mode.value}")
        return JudgeResult(False, None, None, 0.25, self._excerpt(segments, ()), "No clear failure mode detected")

    @staticmethod
    def _excerpt(segments: list[TraceSegment], needles: tuple[str, ...]) -> str:
        if not segments:
            return ""
        if needles:
            for segment in segments:
                lowered = segment.content.lower()
                if any(needle in lowered for needle in needles):
                    return segment.content
        return segments[0].content


class OpenRouterJudgeClient:
    """Runtime judge client for OpenRouter-hosted LLMs."""

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        self.model = model or os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")

    def classify(self, segments: list[TraceSegment], taxonomy: dict[str, Any]) -> JudgeResult:
        if not self.api_key:
            raise NotImplementedError("OpenRouter API key not configured")
        prompt = {
            "taxonomy": taxonomy,
            "trace": [asdict(segment) for segment in segments],
        }
        try:
            import requests
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("requests dependency missing") from exc
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Return JSON with detected, mode, category, confidence, evidence_excerpt, reasoning.",
                    },
                    {"role": "user", "content": json.dumps(prompt)},
                ],
            },
            timeout=120,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        payload = json.loads(content)
        return JudgeResult(
            detected=bool(payload["detected"]),
            mode=payload.get("mode"),
            category=payload.get("category"),
            confidence=float(payload.get("confidence", 0.0)),
            evidence_excerpt=str(payload.get("evidence_excerpt", "")),
            reasoning=str(payload.get("reasoning", "")),
        )


class BedrockJudgeClient:
    """Future-compatible Bedrock client stub."""

    def __init__(self, model_id: str | None = None, region_name: str | None = None) -> None:
        self.model_id = model_id or os.getenv("BEDROCK_MODEL_ID")
        self.region_name = region_name or os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")

    def classify(self, segments: list[TraceSegment], taxonomy: dict[str, Any]) -> JudgeResult:
        raise NotImplementedError("Bedrock judge path is reserved for future-compatible deployment")


def _load_config(config_path: str) -> dict[str, Any]:
    return json.loads(Path(config_path).read_text(encoding="utf-8"))


def _validate_config(config: dict[str, Any]) -> None:
    taxonomy_version = str(config.get("taxonomy_version", "")).strip()
    if taxonomy_version and taxonomy_version != TAXONOMY_VERSION:
        raise ValueError(f"Unsupported taxonomy version: {taxonomy_version}")
    threshold = float(config.get("judge", {}).get("confidence_threshold", 0.55))
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("judge.confidence_threshold must be between 0 and 1")


def _resolve_judge(config: dict[str, Any]) -> JudgeClient:
    judge_cfg = config.get("judge", {})
    provider = str(judge_cfg.get("provider", "mock")).lower()
    if provider == "openrouter":
        return OpenRouterJudgeClient(
            model=str(judge_cfg.get("model") or os.getenv("OPENROUTER_MODEL") or "anthropic/claude-3.5-sonnet"),
            api_key=str(judge_cfg.get("api_key") or os.getenv("OPENROUTER_API_KEY") or ""),
        )
    if provider == "bedrock":
        return BedrockJudgeClient(
            model_id=str(judge_cfg.get("model_id") or os.getenv("BEDROCK_MODEL_ID") or ""),
            region_name=str(judge_cfg.get("region_name") or os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or ""),
        )
    return MockJudgeClient()


def _default_judge(config: dict[str, Any]) -> JudgeClient:
    """Backward-compatible judge resolver used by the tests."""
    return _resolve_judge(config)


def _taxonomy_payload() -> dict[str, Any]:
    return {
        entry.code: {
            "category": entry.category,
            "title": entry.title,
            "description": entry.description,
        }
        for entry in taxonomy_by_code().values()
    }


def _label_from_result(
    *,
    judge_result: JudgeResult,
    segment_index: int | None,
    threshold: float,
) -> FailureLabel:
    detected = bool(judge_result.detected and judge_result.confidence >= threshold)
    mode = judge_result.mode if detected else None
    category = judge_result.category if detected else None
    evidence_excerpt = judge_result.evidence_excerpt if detected else ""
    reasoning = judge_result.reasoning
    return FailureLabel(
        detected=detected,
        mode=mode,
        category=category,
        confidence=judge_result.confidence,
        evidence_excerpt=evidence_excerpt,
        reasoning=reasoning,
        segment_index=segment_index,
    )


def _classify_segments(
    *,
    segments: list[TraceSegment],
    judge: JudgeClient,
    window: int,
    threshold: float = 0.55,
) -> list[FailureLabel]:
    labels: list[FailureLabel] = []
    seen: set[tuple[int | None, str | None, str]] = set()
    taxonomy = _taxonomy_payload()

    def add_label(label: FailureLabel) -> None:
        key = (label.segment_index, label.mode, label.evidence_excerpt)
        if key not in seen:
            seen.add(key)
            labels.append(label)

    for index, segment in enumerate(segments):
        judge_result = judge.classify([segment], taxonomy)
        add_label(_label_from_result(judge_result=judge_result, segment_index=index, threshold=threshold))

    max_window = max(int(window), 2)
    for size in range(2, max_window + 1):
        for start in range(0, max(len(segments) - size + 1, 0)):
            slice_segments = segments[start : start + size]
            if len(slice_segments) < 2:
                continue
            judge_result = judge.classify(slice_segments, taxonomy)
            label = _label_from_result(judge_result=judge_result, segment_index=start, threshold=threshold)
            if label.detected:
                add_label(label)

    if segments:
        trace_result = judge.classify(segments, taxonomy)
        add_label(_label_from_result(judge_result=trace_result, segment_index=None, threshold=threshold))

    return labels


def classify_trace_segments(
    *,
    framework: str,
    trace_id: str,
    source_file: str,
    segments: list[TraceSegment],
    config: dict[str, Any],
    judge: JudgeClient,
) -> RunReport:
    """Classify an in-memory trace payload into a report object."""
    threshold = float(config.get("judge", {}).get("confidence_threshold", 0.55))
    window = int(config.get("parsing", {}).get("segment_window", 6))
    labels = _classify_segments(segments=segments, judge=judge, window=window, threshold=threshold)
    return RunReport(
        run_id=trace_id,
        framework=framework,
        trace_id=trace_id,
        labels=labels,
        segments=segments,
        metadata={
            "source_file": source_file,
            "taxonomy_version": TAXONOMY_VERSION,
            "judge_provider": str(config.get("judge", {}).get("provider", "mock")),
        },
    )


def classify_trace_file(
    *,
    framework: str,
    trace_file: str,
    config_path: str,
    adapter: Any,
    output_db: str | None = None,
    dry_run: bool = False,
) -> RunReport | None:
    """Classify one trace file and optionally persist the run report."""
    config = _load_config(config_path)
    _validate_config(config)
    payload = json.loads(Path(trace_file).read_text(encoding="utf-8"))
    segments = adapter.load_trace(trace_file)
    if not segments and not dry_run:
        raise ValueError(f"No trace segments could be parsed from {trace_file}")

    output_path = output_db or str(config.get("storage", {}).get("output_db", "report/results.duckdb"))
    initialize_db(output_path)

    trace_id = str(payload.get("trace_id", payload.get("run_id", Path(trace_file).stem)))
    run_id = str(payload.get("run_id", trace_id))
    if dry_run:
        _classify_segments(
            segments=segments,
            judge=MockJudgeClient(),
            window=int(config.get("parsing", {}).get("segment_window", 6)),
            threshold=float(config.get("judge", {}).get("confidence_threshold", 0.55)),
        )
        return None

    judge = _default_judge(config)
    report = classify_trace_segments(
        framework=framework,
        trace_id=trace_id,
        source_file=trace_file,
        segments=segments,
        config=config,
        judge=judge,
    )
    report.run_id = run_id
    write_run_report(db_path=output_path, report=report)
    return report
