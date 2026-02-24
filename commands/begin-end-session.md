# Begin / End Session Commands

## Begin Session
- Run `py scripts/begin_session.py`.
- Determine the next session file number and create `sessions/<NNN>-session.md` if no ACTIVE session file exists.
- Initialize or clear `canon/dice-log.md` scratchpad for the session.
- Mark a session start timestamp in `canon/time.json` without advancing in-world time.
- Validate core canon files and perform art render-state verification (`rendered` only when PNG exists).
- Do not modify previous session files.

## End Session
- Canon Keeper validates pending deltas and, once verified, persists them to `canon/*.json`.
- Produce snapshot in `snapshots/` named with session number.
- Archive and clear `canon/dice-log.md` (after verifying its entries appear in session file).
- Deduplicate indexes and write index updates.
- Increment `canon/time.json.session_number`.
- Append Session Ledger Summary to session file if not present (or confirm existing ledger).

**Note:** See `scripts/end_session.py` for the reference implementation.
