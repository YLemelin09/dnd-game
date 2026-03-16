# Campaign Validator and Repair Procedures

## Overview
`Validate` audits campaign files for structural integrity, consistency, and logical coherence without modifying story content or making automatic repairs. It produces a report with passed checks, warnings, errors, and suggested next steps.

`Repair` and `Reconcile` commands remain optional and player-initiated.

## Validate Command - Full Audit Process

### 1. JSON Validity Check
Files to validate:
- `canon/character.json`
- `canon/world.json`
- `canon/systems.json`
- `canon/time.json` (if present)
- `npcs/npc-index.json`
- `locations/location-index.json`
- `items/item-index.json`
- `images/image-index.json` (legacy; parsed for validity only)

Process:
- Attempt to parse each file as valid JSON.
- Report parse errors with file path and error message.
- If all parse successfully, mark as passed.

### 2. Index Integrity Check
Per index file (`npc-index.json`, `location-index.json`, `item-index.json`):
- Verify referenced entity files exist.
- Verify IDs are unique.
- Verify `name` is present and non-empty.

Also identify orphan files:
- Scan entity directories for `.md` files.
- Check whether each entity appears in its index.
- If a file exists but is not indexed, mark it as orphaned.

### 3. Canon Consistency Check
Character state validation should ensure `character.json` contains the fields required by `canon/systems.json`, including:
- `progression`
- `bloodline`
- `regency`
- `conditions`
- `reputation`
- `flags`
- `combat_state`
- Spellcasting fields when applicable

Leveling coherence should verify:
- max 1 level per session
- non-negative milestone requirements
- non-negative progress
- current level remains within the supported range

Class crystallization validation should report pending choices without inventing them.

### 4. Session Log Structure Check
Append-only validation:
- Scan `sessions/*.md` in numeric order.
- Verify numbering is chronological with no unexpected gaps.
- Flag suspicious post-finalization edits when file metadata suggests they occurred.

Session lifecycle coherence (`canon/time.json`):
- If `session_status == "active"`, `active_session_number` should match the latest active session file.
- If `session_status == "closed"`, `last_finalized_session_number` should match the latest finalized session file.
- `active_session_number` may be `null` when `session_status == "closed"`.
- Legacy `session_number` may be retained as an alias of `last_finalized_session_number`.

Deferred logging mode:
- During an active session, it is valid for the session file to contain only a header or sparse content.
- For a finalized session, warn if no recap blocks or equivalent session summary were flushed before close.

Ledger Summary check:
- For each finalized session, scan for `## Session Ledger Summary` or an equivalent ledger section.
- If missing, report a warning.

### 5. Dice Logging Check
Scratchpad versus permanent record:
- Read all entries in `canon/dice-log.md`.
- Read the current session file.
- In deferred logging mode, treat scratchpad-only rolls as acceptable while the session is active.
- For a finalized session, warn if meaningful dice entries were never copied or summarized into the session record (scene recap, dice appendix, or equivalent).

Important:
- Do not automatically move rolls during `Validate`; only report.

## Repair Commands (Optional, Player-Initiated)

### Repair Indexes
What it does:
- Scans entity directories for files not present in their indexes.
- Adds orphan entries to the correct index.
- Removes duplicate index entries while keeping the first valid occurrence.
- Validates indexes and reports all changes.

What it does not do:
- Delete files
- Modify entity file contents
- Change existing valid index entries without cause

### Reconcile Current Session
What it does:
- Extracts mechanical deltas from the latest session file.
- Compares those deltas against current canon files.
- Applies missing deltas to canon when supported by the session record.
- Creates or updates entity canon pages for entities mentioned in the session record.
- Updates indexes if new entities were created.
- Outputs a ledger of all changes made.

What it does not do:
- Close the session lifecycle in `canon/time.json`
- Delete entities
- Modify past session narration
- Run world simulation or offscreen consequences

## Usage Flow
1. Run `Validate`.
2. Review warnings and errors.
3. Optionally run `Repair indexes`.
4. Optionally run `Reconcile current session`.
5. When ready, run `End session`.

## Notes
- `Validate` is non-destructive and safe to run repeatedly.
- Repairs are player-initiated and should never run automatically.
- Reconcile is mid-session safe.
- Version history is still the only reliable way to detect retroactive edits with confidence.
