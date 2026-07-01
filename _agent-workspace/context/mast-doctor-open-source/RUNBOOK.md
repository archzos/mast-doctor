# Runbook

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## Test

```bash
pytest -q
```

## Classify one trace

```bash
mast-doctor classify \
  --framework autogen \
  --trace-file examples/sample_traces/autogen_run_1.json \
  --config config/classifier_config.json \
  --output-db report/results.duckdb
```

## Dry-run validation

```bash
mast-doctor classify \
  --framework autogen \
  --trace-file examples/sample_traces/autogen_run_1.json \
  --config config/classifier_config.json \
  --output-db report/results.duckdb \
  --dry-run
```

## Batch classify

```bash
mast-doctor batch \
  --framework autogen \
  --trace-dir examples/sample_traces \
  --config config/classifier_config.json \
  --output-db report/results.duckdb
```

## Dashboard

```bash
mast-doctor dashboard --db report/results.duckdb --serve
```
