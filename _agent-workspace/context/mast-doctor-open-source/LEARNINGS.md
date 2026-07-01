# Learnings

- The published fixture traces are enough to validate the parser and classifier flow without reaching for live APIs.
- Step repetition is easiest to detect from wording like "repeat", "again", or "same step" in a localized segment.
- Trace-level labels are useful for systemic failures, but segment-level labels remain the primary diagnostic artifact.
- DuckDB inserts need empty-batch guards because a valid trace may not produce every label scope.
- Keeping `_default_judge` as a compatibility hook avoids breaking test monkeypatches while the runtime resolver evolves.
