# Contributing to mast-doctor

Thanks for contributing. This project focuses on trace diagnostics and
taxonomy fidelity, so changes should prioritize correctness and evidence.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
```

## Contribution workflow

1. Fork the repo and create a branch from `main`.
2. Keep pull requests scoped and focused.
3. Add or update tests for behavior changes.
4. Run `pytest` locally before opening the PR.
5. Open a PR with a clear failure-mode impact note.
