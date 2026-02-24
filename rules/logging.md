# Session Logging & Snapshots

- Session files live in `sessions/` and are append-only.
- Each session should include a "Session Ledger Summary" or similar ledger pass section describing deltas applied.
- On End session, Canon Keeper creates a snapshot under `snapshots/` with session-number prefix and archives the dice log.
- Index deduplication and basic integrity checks happen at End session or when the player runs "Repair indexes".

**Ordering:** Files must be named with numeric prefixes (`000-`, `001-`, ...) to preserve chronology.
