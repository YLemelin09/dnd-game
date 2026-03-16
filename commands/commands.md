# Registered Commands

This file lists the engine's top-level commands and their current script or entrypoint mappings.

## Command Map
- `begin session` -> two-phase command
  - Phase A: run `py scripts/begin_session.py` (scaffold only; no story or time advance).
  - Phase B: immediately run Narrative Director to produce the opening DM narration; recap writing is deferred until checkpoint or `end session`.
- `end session` -> `py scripts/end_session.py`
  - Finalizes the latest session after Session Scribe flushes the deferred recap, then reconciles and appends summaries, snapshots, and index updates.
- `art <entity>` -> `py scripts/art_copy.py --entity "<id>"`
  - Runs only on explicit user request for that entity.
- `art sync` -> `py scripts/art_sync.py`
  - Scans entity folders and marks art `rendered` when referenced PNG files exist.
- `backfill art` -> `py scripts/backfill_art.py`
  - `py scripts/backfill_art.py --session N` (list-only default or dry-run style behavior; no changes)
  - `py scripts/backfill_art.py --session N --one` (copy one prompt to clipboard)
  - `py scripts/backfill_art.py --session N --all` (interactive confirm for each suggestion)
- `checkpoint` / `apply` -> Canon Keeper checkpoint actions (doc-only; no standalone script yet)
  - Apply queued deltas, update timeline and open threads, keep canon JSON valid, and flush a recap if needed.
- `status` -> doc-only (read canon state; no standalone script)
- `validate` -> doc-only (no `validate.py` script currently)
  - See `commands/validate.md` and `canon/validator.md`

## Planned / Not Yet Implemented (Script Entry Not Present)
- `repair indexes` -> planned / not yet implemented as a standalone script
  - Refer to `canon/validator.md` repair procedure documentation.
- `reconcile current session` -> planned / not yet implemented as a standalone script
  - Refer to `canon/validator.md` reconcile procedure documentation.

## Other Top-Level Commands (Workflow / Agent Driven)
- `level up` -> agent or workflow-driven (Character Builder), no standalone script listed here

See detailed command docs in `commands/*`.

## Art Prompt Behavior (Interrupt-Driven)
- Art prompts are not auto-copied in background tasks.
- Gameplay agents should mark art as `suggested` and show an `ART SUGGESTION`.
- Run `py scripts/art_copy.py --entity "<entity-id>"` only after explicit user acceptance.

Rules:
- No queue file.
- No bulk prompt dumps.
- Prompt text is never printed in chat.
- No background prompt-copy execution without explicit user action.
