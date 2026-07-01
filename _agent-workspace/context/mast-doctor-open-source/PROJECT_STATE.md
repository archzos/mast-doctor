# Project State

## Done

- Taxonomy source of truth with 14 fixed MAST modes.
- Trace normalization for AutoGen, CrewAI, and LangGraph-style fixtures.
- Deterministic mock judge plus OpenRouter and Bedrock-compatible judge paths.
- Per-segment, sliding-window, and whole-trace classification.
- DuckDB persistence for runs, segment labels, trace labels, and source metadata.
- Streamlit dashboard and CLI entrypoints.
- Tests covering taxonomy, parser normalization, classifier behavior, and report writes.

## Current shape

- The repo is self-contained and validated locally with pytest.
- CLI dry-run validates config, parsing, DB schema, and classifier wiring without live judge calls.

## Remaining release work

- GitHub publishing, repository topics, and branch protection are not completed from this workspace.
- Post-v1 extension issues and any external release automation still need the GitHub side of the workflow.
