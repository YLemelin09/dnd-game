# Session Logging and Snapshots

- Session files live in `sessions/` and are append-only.
- Active play may use deferred logging mode: recap blocks do not need to be written every turn.
- Before `end session` finalization, the current session must contain recap blocks that summarize unflushed play since the last checkpoint.
- Each session should include a `Session Ledger Summary` or similar ledger pass section describing deltas applied.
- On `end session`, Canon Keeper creates a snapshot under `snapshots/` with a session-number prefix and archives or clears the dice log.
- Index deduplication and basic integrity checks happen at `end session` or when the player runs `Repair indexes`.

Ordering:
- Files must be named with numeric prefixes (`000-`, `001-`, ...) to preserve chronology.
