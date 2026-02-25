# Begin / End Session Commands

## Begin Session
- Run `py scripts/begin_session.py`.
- Determine the next session file number and create `sessions/<NNN>-session.md` if no ACTIVE session file exists.
- Create the session header and an initial `### Scene 1 — ...` placeholder block.
- Initialize or clear `canon/dice-log.md` scratchpad for the session.
- Mark a session start timestamp and set lifecycle state in `canon/time.json` (`session_status=active`, `active_session_number=<N>`) without advancing in-world time.
- Validate core canon files and perform art render-state verification (`rendered` only when PNG exists).
- Do not modify previous session files.
- During play, Session Scribe appends scene recaps continuously.

## End Session
- Canon Keeper validates pending deltas and, once verified, persists them to `canon/*.json`.
- End Session finalizes and validates; it does not reconstruct the session narrative from chat history.
- Produce snapshot in `snapshots/` named with session number.
- Archive and clear `canon/dice-log.md` (after verifying its entries appear in session file).
- Deduplicate indexes and write index updates.
- Close the session lifecycle state in `canon/time.json`.
- Append Session Ledger Summary to session file if not present (or confirm existing ledger).

**Note:** See `scripts/end_session.py` for the reference implementation.
