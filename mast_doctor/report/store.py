"""DuckDB persistence layer for classified traces and report metadata."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from mast_doctor.models import FailureLabel, RunReport, TraceSegment


def initialize_db(db_path: str) -> None:
    """Create report tables if absent."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                framework TEXT NOT NULL,
                trace_id TEXT NOT NULL,
                source_file TEXT NOT NULL,
                taxonomy_version TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                metadata_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS segment_labels (
                run_id TEXT NOT NULL,
                detected BOOLEAN NOT NULL,
                mode TEXT,
                category TEXT,
                confidence DOUBLE NOT NULL,
                evidence_excerpt TEXT NOT NULL,
                reasoning TEXT NOT NULL,
                segment_index INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trace_labels (
                run_id TEXT NOT NULL,
                detected BOOLEAN NOT NULL,
                mode TEXT,
                category TEXT,
                confidence DOUBLE NOT NULL,
                evidence_excerpt TEXT NOT NULL,
                reasoning TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trace_segments (
                run_id TEXT NOT NULL,
                segment_index INTEGER NOT NULL,
                agent_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT,
                metadata_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS framework_metadata (
                run_id TEXT NOT NULL,
                framework TEXT NOT NULL,
                source_file TEXT NOT NULL,
                trace_id TEXT NOT NULL
            )
            """
        )


def write_run_report(*, db_path: str, report: RunReport) -> None:
    """Persist one run report and its labels."""
    initialize_db(db_path)
    with duckdb.connect(db_path) as conn:
        conn.execute("DELETE FROM segment_labels WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM trace_labels WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM trace_segments WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM framework_metadata WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM runs WHERE run_id = ?", [report.run_id])
        source_file = str(report.metadata.get("source_file", ""))
        taxonomy_version = str(report.metadata.get("taxonomy_version", "mast-v1"))
        conn.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                report.run_id,
                report.framework,
                report.trace_id,
                source_file,
                taxonomy_version,
                datetime.now(UTC).replace(tzinfo=None),
                json.dumps(report.metadata),
            ],
        )
        conn.execute(
            "INSERT INTO framework_metadata VALUES (?, ?, ?, ?)",
            [report.run_id, report.framework, source_file, report.trace_id],
        )
        segment_rows = [
            [
                report.run_id,
                index,
                segment.agent_id,
                segment.action_type,
                segment.content,
                segment.timestamp,
                json.dumps(segment.metadata),
            ]
            for index, segment in enumerate(report.segments)
        ]
        if segment_rows:
            conn.executemany(
                "INSERT INTO trace_segments VALUES (?, ?, ?, ?, ?, ?, ?)",
                segment_rows,
            )
        segment_label_rows = [
            [
                report.run_id,
                label.detected,
                label.mode,
                label.category,
                label.confidence,
                label.evidence_excerpt,
                label.reasoning,
                label.segment_index,
            ]
            for label in report.labels
            if label.segment_index is not None
        ]
        if segment_label_rows:
            conn.executemany(
                "INSERT INTO segment_labels VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                segment_label_rows,
            )
        trace_label_rows = [
            [
                report.run_id,
                label.detected,
                label.mode,
                label.category,
                label.confidence,
                label.evidence_excerpt,
                label.reasoning,
            ]
            for label in report.labels
            if label.segment_index is None
        ]
        if trace_label_rows:
            conn.executemany(
                "INSERT INTO trace_labels VALUES (?, ?, ?, ?, ?, ?, ?)",
                trace_label_rows,
            )


def fetch_latest_run(db_path: str) -> dict[str, object] | None:
    """Fetch the latest run payload for dashboard rendering."""
    initialize_db(db_path)
    with duckdb.connect(db_path) as conn:
        run = conn.execute(
            """
            SELECT run_id, framework, trace_id, source_file, taxonomy_version, metadata_json
            FROM runs
            ORDER BY created_at DESC
            LIMIT 1
            """
        ).fetchone()
        if run is None:
            return None
        labels = conn.execute(
            """
            SELECT detected, mode, category, confidence, evidence_excerpt, reasoning, segment_index
            FROM segment_labels
            WHERE run_id = ?
            ORDER BY segment_index NULLS LAST, mode NULLS LAST
            """,
            [run[0]],
        ).fetchall()
        trace_labels = conn.execute(
            """
            SELECT detected, mode, category, confidence, evidence_excerpt, reasoning
            FROM trace_labels
            WHERE run_id = ?
            """,
            [run[0]],
        ).fetchall()
    return {
        "run_id": run[0],
        "framework": run[1],
        "trace_id": run[2],
        "source_file": run[3],
        "taxonomy_version": run[4],
        "metadata": json.loads(run[5]),
        "labels": [
            {
                "detected": row[0],
                "mode": row[1],
                "category": row[2],
                "confidence": row[3],
                "evidence_excerpt": row[4],
                "reasoning": row[5],
                "segment_index": row[6],
            }
            for row in labels
        ]
        + [
            {
                "detected": row[0],
                "mode": row[1],
                "category": row[2],
                "confidence": row[3],
                "evidence_excerpt": row[4],
                "reasoning": row[5],
                "segment_index": None,
            }
            for row in trace_labels
        ],
    }


def fetch_dashboard_payload(db_path: str) -> dict[str, object]:
    """Return summary payloads for dashboard rendering."""
    initialize_db(db_path)
    with duckdb.connect(db_path) as conn:
        latest = fetch_latest_run(db_path)
        framework_counts = conn.execute(
            """
            SELECT framework, COUNT(*) AS count
            FROM runs
            GROUP BY framework
            ORDER BY count DESC, framework
            """
        ).fetchall()
        mode_counts = conn.execute(
            """
            SELECT COALESCE(mode, 'unclassified') AS mode, COUNT(*) AS count
            FROM (
                SELECT mode FROM segment_labels
                UNION ALL
                SELECT mode FROM trace_labels
            )
            GROUP BY mode
            ORDER BY count DESC, mode
            """
        ).fetchall()
        category_counts = conn.execute(
            """
            SELECT COALESCE(category, 'unclassified') AS category, COUNT(*) AS count
            FROM (
                SELECT category FROM segment_labels
                UNION ALL
                SELECT category FROM trace_labels
            )
            GROUP BY category
            ORDER BY count DESC, category
            """
        ).fetchall()
        confidence_rows = conn.execute(
            """
            SELECT confidence
            FROM segment_labels
            UNION ALL
            SELECT confidence
            FROM trace_labels
            """
        ).fetchall()
        run_rollups = conn.execute(
            """
            SELECT
              r.framework,
              COUNT(DISTINCT r.run_id) AS run_count,
              AVG(label_stats.label_count) AS avg_label_count
            FROM runs r
            LEFT JOIN (
              SELECT run_id, COUNT(*) AS label_count
              FROM (
                SELECT run_id FROM segment_labels
                UNION ALL
                SELECT run_id FROM trace_labels
              )
              GROUP BY run_id
            ) label_stats ON r.run_id = label_stats.run_id
            GROUP BY r.framework
            ORDER BY run_count DESC, r.framework
            """
        ).fetchall()
        run_trends = conn.execute(
            """
            SELECT
              r.created_at,
              r.framework,
              COUNT(*) AS label_count
            FROM runs r
            LEFT JOIN (
              SELECT run_id FROM segment_labels
              UNION ALL
              SELECT run_id FROM trace_labels
            ) labels ON r.run_id = labels.run_id
            GROUP BY r.created_at, r.framework
            ORDER BY r.created_at ASC, r.framework ASC
            """
        ).fetchall()
    return {
        "latest": latest,
        "framework_counts": [{"framework": row[0], "count": row[1]} for row in framework_counts],
        "mode_counts": [{"mode": row[0], "count": row[1]} for row in mode_counts],
        "category_counts": [{"category": row[0], "count": row[1]} for row in category_counts],
        "confidence_values": [row[0] for row in confidence_rows],
        "run_rollups": [
            {"framework": row[0], "run_count": row[1], "avg_label_count": row[2]}
            for row in run_rollups
        ],
        "run_trends": [
            {"created_at": str(row[0]), "framework": row[1], "label_count": row[2]}
            for row in run_trends
        ],
    }
