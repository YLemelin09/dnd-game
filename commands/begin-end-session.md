# Begin / End Session Commands

## Begin Session
- `begin session` is a two-phase command.
- Phase A: run `py scripts/begin_session.py` (session scaffold only).
- Phase B: immediately run Narrative Director to produce the opening DM narration.
- `begin session` is not complete until the opening DM scene appears in chat (ND); file creation alone is insufficient.
- Run `py scripts/begin_session.py`.
- Determine the next session file number and create `sessions/<NNN>-session.md` if no ACTIVE session file exists.
- Create the session header for deferred logging mode; no scene recap placeholder is required.
- Initialize or clear `canon/dice-log.md` scratchpad for the session.
- Mark a session start timestamp and set lifecycle state in `canon/time.json` (`session_status=active`, `active_session_number=<N>`) without advancing in-world time.
- Validate core canon files and perform art render-state verification (`rendered` only when PNG exists).
- Do not modify previous session files.
- During play, recap writes are deferred unless the player triggers `checkpoint` / `apply` or a scene break needs an audit trail.

## End Session
- Session Scribe flushes the deferred recap blocks for the session before finalization.
- Canon Keeper validates pending deltas and, once verified, persists them to `canon/*.json`.
- End Session finalizes and validates after the deferred recap is present in the session file.
- Produce snapshot in `snapshots/` named with session number.
- Archive and clear `canon/dice-log.md` (after appending any needed dice appendix or recap support to the session file).
- Deduplicate indexes and write index updates.
- Close the session lifecycle state in `canon/time.json`.
- Append Session Ledger Summary to the session file if not present (or confirm an existing ledger).

Note: See `scripts/end_session.py` for the reference implementation.
