# ArchzOS Agent Architecture Context

`mast-doctor` is the diagnostic layer for ArchzOS multi-agent observability.
It classifies trace evidence into the MAST failure taxonomy and turns raw
execution logs into per-run failure-mode reports.

## 1) Why this repo exists

Multi-agent systems often fail in ways that are invisible from final outputs.
`mast-doctor` exposes those failures directly by normalizing traces, running a
judge-backed taxonomy classifier, and persisting evidence-backed labels.

## 2) Where it fits

- `trifecta-guard`: runtime security enforcement.
- `abstain-bench`: confidence and abstention calibration.
- `passk-reliability`: repeated-run reliability and variance.
- `mast-doctor`: failure-mode diagnosis for multi-agent traces.

## 3) Forward-looking fit

This tool can later be applied to internal NEXUS-50 traces for observability
and agent-system debugging, but that is a future integration note rather than a
current product claim.
