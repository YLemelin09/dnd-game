# Campaign Validator & Repair Procedures

## Overview
The **Validate** command audits all campaign files for structural integrity, consistency, and logical coherence **without modifying story content or making automatic repairs**. It produces a detailed report with suggested fixes that the player/DM can approve or apply on demand.

The **Repair** and **Reconcile** commands are optional, player-initiated procedures for fixing reported issues.

---

## Validate Command - Full Audit Process

### 1. JSON Validity Check
**Files to validate:**
- `canon/character.json`
- `canon/world.json`
- `canon/systems.json`
- `canon/time.json` (if present)
- `npcs/npc-index.json`
- `locations/location-index.json`
- `items/item-index.json`
- `images/image-index.json` (legacy; parsed for validity but no queue semantics enforced)

**Process:**
- Attempt to parse each file as valid JSON.
- Report any parse errors with file path and error message.
- If all parse successfully, mark as ✅ Passed.

**Example Error Report:**
```
❌ canon/character.json - Parse error at line 42: Unexpected token '}'.
Suspected missing comma before closing brace.
```

---

### 2. Index Integrity Check
**Per index file (npc-index.json, location-index.json, item-index.json):**

(legacy image-index.json is not treated as a regular index but should still be valid JSON)

**For each index entry:**
- Verify the referenced entity file exists:
  - NPC: `npcs/<id>/<id>.md`
  - Location: `locations/<id>/<id>.md`
  - Item: `items/<id>/<id>.md`
  - Image (entity-local examples): `npcs/<id>/<id>-portrait.png`, `locations/<id>/<id>-view.png`, `items/<id>/<id>.png`
- Verify ID is unique (no duplicate IDs in same index)
- Verify `name` field is present and non-empty

**Identify orphan files:**
- Scan directory (e.g., `npcs/`) for all `.md` files
- Check if each file's ID (derived from filename or front-matter) appears in the index
- If file exists but is not indexed, mark as orphan

**Report Format:**
```
⚠️ npc-index.json - Missing file for entry "garrik": /npcs/garrik/garrik.md not found.
⚠️ locations-index.json - Duplicate ID "crooked-lantern" found at entries [2, 5].
✅ npcs/ - No orphan files detected.
❌ items-index.json - Orphan file /items/mysterious-artifact/mysterious-artifact.md exists but not indexed.
```

---

### 3. Canon Consistency Check
**Character state validation:**
- Ensure `character.json` contains all fields required by `canon/systems.json`:
  - `progression` (milestones_completed, milestones_pending, next_level_requirements, class_leans)
  - `bloodline` (awakened, abilities_locked, potential_classes)
  - `regency` (locked, blood_points, holdings)
  - `conditions` (array of active effects)
  - `reputation` (object with faction keys)
  - `flags` (boolean state tracking)
  - `combat_state` (active, round, participants)
  - Spellcasting fields if applicable (cantrips, prepared_spells, known_spells)

**Leveling rules coherence:**
- `progression.next_level_requirements.max_per_session` == 1 ✅
- `progression.next_level_requirements.required` is array of non-negative integers (e.g., [1, 2, 3]) ✅
- `progression.next_level_requirements.progress` is non-negative integer ✅
- Current level <= max supported level ✅

**Class crystallization validation:**
- If `class` != "Unawakened" and `subclass` field exists in systems.json:
  - If `subclass` is null, mark as ⚠️ "Pending subclass choice" (not an error unless required)
  - If `subclass` is set but `prepared_spells` or `domain` is missing and required, mark as ❌ "Missing required spell/domain selection"
- Do NOT invent missing choices; only report as pending.

**Report Format:**
```
✅ character.json - All required fields present.
✅ Leveling rules coherent (max 1/session, progress 0/3 for level 3, valid).
⚠️ Class crystallization - Class Unawakened, subclass/domain fields null (expected).
❌ Bloodline abilities require spells but cantrips array is empty.
```

---

### 4. Session Log Structure Check
**Append-only validation:**
- Scan `sessions/*.md` files and sort by filename (e.g., 000-campaign-premise.md, 001-session.md, 002-session.md).
- Verify files are in chronological order and gaps are <= 1 (no missing session numbers).
- For each session, check that content is append-only (no deletions or retroactive edits to past narration).
  - In practice: flag if a session file has been edited after it was finalized.
  - (Validator cannot detect retroactive edits without version history; note this limitation.)

**Session lifecycle coherence (`canon/time.json`):**
- Read:
  - `active_session_number`
  - `last_finalized_session_number`
  - `session_status` (`"active"` or `"closed"`)
  - `last_updated_utc` (optional)
- Coherence rules:
  - If `session_status == "active"`, `active_session_number` should match the latest active session file (e.g., `sessions/002-session.md`).
  - If `session_status == "closed"`, `last_finalized_session_number` should match the latest finalized session file.
  - `active_session_number` may be `null` when `session_status == "closed"` (valid; do not flag).
  - Legacy `session_number` may be retained for compatibility and treated as an alias of `last_finalized_session_number`.
- Example:
  - If `session_status: "active"` and `active_session_number: 2`, `sessions/002-session.md` is expected and should not be reported as a mismatch.

**Ledger Summary check:**
- For each finalized session (where `last_finalized_session_number > 0` or legacy `session_number > 0`), scan for a section like "## Session Ledger Summary" or "### Ledger Pass".
- If missing, mark as ⚠️ "No ledger summary found; recommended to add for audit trail."

**Report Format:**
```
✅ Sessions chronological (000, 001; no gaps).
✅ Session 001 ledger summary present.
⚠️ Session file 001-session.md was last edited 5 days ago (after session ended); consider archiving.
⚠️ canon/time.json reports `session_status: "active"` with `active_session_number: 2`; `sessions/002-session.md` exists (coherent).
```

---

### 5. Dice Logging Check
**Scratchpad vs. permanent log:**
- Read all entries in `canon/dice-log.md` (session scratchpad).
- Read all roll entries in the current session file (e.g., `sessions/001-session.md`).
- For each scratchpad entry, verify it appears verbatim (or with minor formatting) in the current session file.
- If a roll exists in scratchpad but not in session file, flag as ⚠️ "Roll missing from permanent log".

**Important:** Do NOT automatically move rolls during Validate; only report.

**Report Format:**
```
✅ All scratchpad rolls (5 total) logged in permanent session file.
⚠️ Scratchpad contains DC 12 Insight check (rolled 8): NOT FOUND in session file. User may need to manually add before "End session".
```

---

### 6. Overall Output Format

Sample Validate report:

```
═══════════════════════════════════════════════════════════════════
                    CAMPAIGN VALIDATOR REPORT
                    Session: 1 | Timestamp: 2026-02-24 14:32
═══════════════════════════════════════════════════════════════════

✅ JSON VALIDITY
  ✅ canon/character.json - Valid
  ✅ canon/world.json - Valid
  ✅ canon/systems.json - Valid
  ✅ canon/time.json - Valid
  ✅ All index files - Valid

⚠️  INDEX INTEGRITY
  ⚠️  Items Index - Orphan file detected: items/mystery-key/mystery-key.md
      Suggested fix: "Repair indexes" will add entry

❌ CANON CONSISTENCY
  ❌ Character.json missing 'conditions' array
      Suggested fix: Manually add "conditions": [] to character.json

✅ SESSION LOG STRUCTURE
  ✅ Sessions chronological (no gaps)
  ✅ Session lifecycle coherent with time.json (`active_session_number` / `last_finalized_session_number` / `session_status`)
  ✅ Ledger summaries present

✅ DICE LOGGING
  ✅ All scratchpad rolls logged in permanent session

═══════════════════════════════════════════════════════════════════
SUMMARY: 5 Checks Passed, 1 Warning, 1 Error
NEXT STEPS:
  1. Add "conditions" array to character.json manually
  2. Run "Repair indexes" to add orphan items entries
  3. Run "Validate" again to confirm all issues resolved
═══════════════════════════════════════════════════════════════════
```

---

## Repair Commands (Optional, Player-Initiated)

### Repair Indexes
**What it does:**
- Scans all entity directories (npcs/, locations/, items/, images/) for files not present in their corresponding indexes.
- For each orphan file, adds a new entry to the index with:
  - ID: derived from filename (e.g., mystery-key/mystery-key.md → "mystery-key")
  - name: extracted from file front-matter or filename (title-cased)
  - description: optional; left blank or auto-populated if file has metadata
- Removes duplicate index entries (keeping first occurrence)
- Validates indexes and reports all changes

**Does NOT:**
- Delete any files
- Modify entity file contents
- Change existing valid index entries

**Output:**
```
✅ Added 1 orphan item to items-index.json: "mystery-key"
✅ Removed 1 duplicate NPC entry: "garrik" (was present twice)
✅ Indexes validated - all entries coherent and unique
```

---

### Reconcile Current Session
**What it does:**
- Extracts mechanical deltas from the latest session file (character state changes, NPC/location/item updates, reputation shifts, milestone triggers).
- Compares deltas against current `canon/character.json`, `canon/world.json`, and entity pages.
- Applies missing deltas to canon (e.g., if session narration says "HP down to 15" but canon still shows 19, apply delta).
- Creates or updates NPC/location/item canon pages for entities mentioned in session narrative.
- Updates indexes if new entities were created.
- Outputs a ledger of all changes made.

**Does NOT:**
- Update `canon/time.json` session lifecycle fields (`last_finalized_session_number`, `session_status`; legacy `session_number` may also be updated) (that only happens on "End session")
- Delete any entities
- Modify session narration
- Run World Simulation Engine or offscreen consequences (those happen at End session)

**Output:**
```
✅ Applied 3 deltas:
   - HP: 19 → 15 (combat damage)
   - gold_sp: 20 → 18 (purchased lodging)
   - reputation.resistance: "unknown" → "trusted"
✅ Created/updated entities: Mirelle (NPC), Tanners' Shack (location)
✅ Indexes synchronized
Ledger summary appended to session file
```

---

## Usage Flowchart

```
Player Command: "Validate"
    ↓
Run full audit (6 checks)
    ↓
Output report with ✅ ⚠️ ❌
    ↓
Report suggests repair commands
    ↓
Player (optional): "Repair indexes"
    ↓
Fix orphans and duplicates; report changes
    ↓
Player (optional): "Reconcile current session"
    ↓
Sync canon with session deltas; report changes
    ↓
Player (when ready): "End session"
    ↓
Full finalization: close active session, update finalized session fields, archive snapshot, clear dice log
```

---

## Notes

- **Validate is non-destructive:** Always safe to run multiple times.
- **Repairs are player-initiated:** Never run automatically; DM reviews report and decides.
- **Reconcile is mid-session safe:** Can be run at any point to sync state without finalizing the session.
- **Version history:** Validator cannot detect retroactive edits to session files. Consider version control (git) for audit trail if needed.

---

**Last Updated:** Validator & Repair Commands Formalized
**Applicable To:** All campaign sessions
