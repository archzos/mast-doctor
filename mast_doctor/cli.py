"""Command-line interface for classifying traces and serving dashboards."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mast_doctor.adapters import AutoGenAdapter, CrewAIAdapter, LangGraphAdapter
from mast_doctor.classifier import classify_trace_file
from mast_doctor.report.dashboard import render
from mast_doctor.report.store import fetch_latest_run


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mast-doctor")
    sub = parser.add_subparsers(dest="command", required=True)

    classify = sub.add_parser("classify")
    classify.add_argument("--framework", required=True)
    classify.add_argument("--trace-file", required=True)
    classify.add_argument("--config", default="config/classifier_config.json")
    classify.add_argument("--output-db", default="report/results.duckdb")
    classify.add_argument("--dry-run", action="store_true")

    batch = sub.add_parser("batch")
    batch.add_argument("--framework", required=True)
    batch.add_argument("--trace-dir", required=True)
    batch.add_argument("--config", default="config/classifier_config.json")
    batch.add_argument("--output-db", default="report/results.duckdb")
    batch.add_argument("--dry-run", action="store_true")

    dashboard = sub.add_parser("dashboard")
    dashboard.add_argument("--db", default="report/results.duckdb")
    dashboard.add_argument("--serve", action="store_true")

    return parser


def _framework_adapter(framework: str):
    fw = framework.lower()
    if fw == "autogen":
        return AutoGenAdapter()
    if fw == "crewai":
        return CrewAIAdapter()
    if fw == "langgraph":
        return LangGraphAdapter()
    raise ValueError(f"Unsupported framework: {framework}")


def main() -> None:
    """Entrypoint for the mast-doctor CLI."""
    args = _build_parser().parse_args()

    if args.command == "classify":
        adapter = _framework_adapter(args.framework)
        report = classify_trace_file(
            framework=args.framework,
            trace_file=args.trace_file,
            config_path=args.config,
            adapter=adapter,
            output_db=args.output_db,
            dry_run=bool(args.dry_run),
        )
        if report is not None:
            print(json.dumps({"run_id": report.run_id, "framework": report.framework, "trace_id": report.trace_id}, indent=2))
        return

    if args.command == "batch":
        trace_dir = Path(args.trace_dir)
        for trace_file in sorted(trace_dir.glob("*.json")):
            classify_trace_file(
                framework=args.framework,
                trace_file=str(trace_file),
                config_path=args.config,
                adapter=_framework_adapter(args.framework),
                output_db=args.output_db,
                dry_run=bool(args.dry_run),
            )
        return

    if args.command == "dashboard":
        if args.serve:
            import subprocess

            subprocess.run([sys.executable, "-m", "streamlit", "run", str(Path(__file__).parent / "report" / "dashboard.py"), "--", "--db", args.db], check=True)
            return
        latest = fetch_latest_run(args.db)
        print(json.dumps(latest, indent=2) if latest else "No runs found.")
