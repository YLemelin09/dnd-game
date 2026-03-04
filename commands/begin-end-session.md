# Begin / End Session Commands

## Begin Session
- `begin session` is a two-phase command.
- Phase A: run `py scripts/begin_session.py` (session scaffold only).
- Phase B: immediately run Narrative Director to produce the Session `00x` opening scene DM narration, then Session Scribe appends the Scene 1 recap block.
- `begin session` is not complete until the opening DM scene appears in chat (ND); file creation alone is insufficient.
- Session Scribe must write Scene 1 immediately after that opening ND output.
- Run `py scripts/begin_session.py`.
- Determine the next session file number and create `sessions/<NNN>-session.md` if no ACTIVE session file exists.
- Create the session header and an initial `### Scene 1 — ...` placeholder block.
- Initialize or clear `canon/dice-log.md` scratchpad for the session.
- Mark a session start timestamp and set lifecycle state in `canon/time.json` (`session_status=active`, `active_session_number=<N>`) without advancing in-world time.
- Validate core canon files and perform art render-state verification (`rendered` only when PNG exists).
- Do not modify previous session files.
- During play, Session Scribe appends scene recaps continuously (including immediately after the opening ND narration in Phase B).

## End Session
- Canon Keeper validates pending deltas and, once verified, persists them to `canon/*.json`.
- End Session finalizes and validates; it does not reconstruct the session narrative from chat history.
- Produce snapshot in `snapshots/` named with session number.
- Archive and clear `canon/dice-log.md` (after verifying its entries appear in session file).
- Deduplicate indexes and write index updates.
- Close the session lifecycle state in `canon/time.json`.
- Append Session Ledger Summary to session file if not present (or confirm existing ledger).

**Note:** See `scripts/end_session.py` for the reference implementation.
