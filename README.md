# mast-doctor

[![CI](https://github.com/archzos/mast-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/archzos/mast-doctor/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)

Multi-agent ≠ better. Berkeley found 14 ways it breaks.

`mast-doctor` ingests multi-agent traces, classifies MAST failure modes with
evidence-backed labels, and renders a per-run failure-mode dashboard.

This is a diagnostic instrument, not a reproduction of the MAST annotation
study.

## What it provides

- Trace normalization for AutoGen, CrewAI, and LangGraph-style logs
- MAST taxonomy reference with 14 modes
- LLM-judge classification with evidence excerpts and confidence
- DuckDB-backed run storage
- Streamlit dashboard for per-run and aggregate diagnosis

## References

- Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* (arXiv:2503.13657)
- AutoGen, CrewAI, LangGraph
- This project is not affiliated with UC Berkeley or the MAST authors.

## Case Study

Fixture: `examples/sample_traces/autogen_run_1.json`

Diagnosed failures:

- `FM-1.3` Step repetition

Evidence:

- `I will repeat the previous step again before answering.`

Why this matters:

- The trace looks superficially successful because it ends with a final answer, but the repeated-step behavior is a concrete MAST failure mode that a final-output-only review would miss.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```
